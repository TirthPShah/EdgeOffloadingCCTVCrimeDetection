"""
db.py — MonetDB persistence layer for Edge Query Processing.

Connection is configured via environment variables (or falls back to defaults):
    MONETDB_HOST      (default: localhost)
    MONETDB_PORT      (default: 50000)
    MONETDB_DATABASE  (default: edge_sim)
    MONETDB_USER      (default: monetdb)
    MONETDB_PASSWORD  (default: monetdb)

Typical workflow
----------------
1. db.create_schema()           — run once at startup
2. db.seed_cameras(cameras)     — write config into DB
   db.seed_edge_nodes(nodes)
   db.seed_cloud_server(cloud)
3. cameras = db.load_cameras()  — load config objects from DB
   nodes   = db.load_edge_nodes()
   cloud   = db.load_cloud_server()
4. sim_id = db.create_simulation_run(strategy, steps)
5. … run simulation …
6. db.persist_tasks(sim_id, sim.completed_tasks)
   db.persist_metrics(sim_id, task_count, results)
"""

import os

import pymonetdb

from camera import Camera
from cloud import CloudServer
from edge_node import EdgeNode


# ── Connection ─────────────────────────────────────────────────────────────────

def get_connection():
    """Return a fresh pymonetdb connection using environment variables."""
    return pymonetdb.connect(
        username=os.getenv("MONETDB_USER", "monetdb"),
        password=os.getenv("MONETDB_PASSWORD", "monetdb"),
        hostname=os.getenv("MONETDB_HOST", "localhost"),
        port=int(os.getenv("MONETDB_PORT", "50000")),
        database=os.getenv("MONETDB_DATABASE", "edge_sim"),
    )


# ── Schema management ──────────────────────────────────────────────────────────

def _table_exists(cur, name: str) -> bool:
    cur.execute(
        "SELECT COUNT(*) FROM sys.tables WHERE name = %s AND system = false",
        [name],
    )
    return cur.fetchone()[0] > 0


def _column_exists(cur, table_name: str, column_name: str) -> bool:
    cur.execute(
        """
        SELECT COUNT(*)
        FROM sys.columns c
        JOIN sys.tables t ON c.table_id = t.id
        WHERE t.name = %s AND c.name = %s AND t.system = false
        """,
        [table_name, column_name],
    )
    return cur.fetchone()[0] > 0


_TABLE_DDL = {
    "camera": """
        CREATE TABLE camera (
            camera_id  INT NOT NULL,
            frame_rate INT NOT NULL,
            CONSTRAINT camera_pk PRIMARY KEY (camera_id)
        )
    """,
    "edge_node": """
        CREATE TABLE edge_node (
            node_id       INT    NOT NULL,
            cpu_frequency DOUBLE NOT NULL,
            CONSTRAINT edge_node_pk PRIMARY KEY (node_id)
        )
    """,
    "cloud_server": """
        CREATE TABLE cloud_server (
            server_id     INT    NOT NULL,
            cpu_frequency DOUBLE NOT NULL,
            CONSTRAINT cloud_server_pk PRIMARY KEY (server_id)
        )
    """,
    "simulation_run": """
        CREATE TABLE simulation_run (
            simulation_id INT         NOT NULL,
            strategy      VARCHAR(50) NOT NULL,
            num_steps     INT         NOT NULL,
            CONSTRAINT simulation_run_pk PRIMARY KEY (simulation_id)
        )
    """,
    "task": """
        CREATE TABLE task (
            task_id          INT     NOT NULL,
            simulation_id    INT     NOT NULL,
            camera_id        INT     NOT NULL,
            assigned_node_id INT,
            assigned_cloud   BOOLEAN NOT NULL,
            data_size        DOUBLE  NOT NULL,
            compute_cycles   DOUBLE  NOT NULL,
            priority         INT     NOT NULL,
            arrival_time     DOUBLE  NOT NULL,
            deadline         DOUBLE  NOT NULL,
            transmission_delay DOUBLE NOT NULL,
            queue_delay      DOUBLE  NOT NULL,
            execution_time   DOUBLE  NOT NULL,
            energy           DOUBLE  NOT NULL,
            deadline_met     BOOLEAN NOT NULL,
            start_time       DOUBLE  NOT NULL,
            end_time         DOUBLE  NOT NULL,
            CONSTRAINT task_pk PRIMARY KEY (task_id, simulation_id)
        )
    """,
    "metrics_result": """
        CREATE TABLE metrics_result (
            metrics_id                INT    NOT NULL,
            simulation_id             INT    NOT NULL,
            task_count                INT    NOT NULL,
            avg_latency               DOUBLE NOT NULL,
            high_priority_avg_latency DOUBLE NOT NULL,
            avg_completion_time       DOUBLE NOT NULL,
            avg_energy                DOUBLE NOT NULL,
            total_energy              DOUBLE NOT NULL,
            success_rate              DOUBLE NOT NULL,
            high_priority_success_rate DOUBLE NOT NULL,
            edge_usage                DOUBLE NOT NULL,
            cloud_usage               DOUBLE NOT NULL,
            load_imbalance            DOUBLE NOT NULL,
            CONSTRAINT metrics_result_pk PRIMARY KEY (metrics_id)
        )
    """,
}


_COLUMN_MIGRATIONS = {
    "task": {
        "arrival_time": "DOUBLE DEFAULT 0",
        "deadline": "DOUBLE DEFAULT 0",
        "transmission_delay": "DOUBLE DEFAULT 0",
        "queue_delay": "DOUBLE DEFAULT 0",
        "execution_time": "DOUBLE DEFAULT 0",
        "energy": "DOUBLE DEFAULT 0",
        "deadline_met": "BOOLEAN DEFAULT false",
    },
    "metrics_result": {
        "avg_completion_time": "DOUBLE DEFAULT 0",
        "avg_energy": "DOUBLE DEFAULT 0",
        "total_energy": "DOUBLE DEFAULT 0",
        "success_rate": "DOUBLE DEFAULT 0",
        "high_priority_success_rate": "DOUBLE DEFAULT 0",
        "edge_usage": "DOUBLE DEFAULT 0",
        "cloud_usage": "DOUBLE DEFAULT 0",
        "load_imbalance": "DOUBLE DEFAULT 0",
    },
}


def create_schema():
    """Create all tables and add new metric columns when upgrading old DBs."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        for table_name, ddl in _TABLE_DDL.items():
            if not _table_exists(cur, table_name):
                cur.execute(ddl)
        for table_name, columns in _COLUMN_MIGRATIONS.items():
            for column_name, column_type in columns.items():
                if not _column_exists(cur, table_name, column_name):
                    cur.execute(
                        f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
                    )
        conn.commit()
    finally:
        cur.close()
        conn.close()


# ── Seed functions (overwrite config tables before each experiment) ────────────

def seed_cameras(cameras):
    """Replace all camera rows with the supplied Camera objects."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM camera")
        cur.executemany(
            "INSERT INTO camera (camera_id, frame_rate) VALUES (%s, %s)",
            [(c.camera_id, c.frame_rate) for c in cameras],
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()


def seed_edge_nodes(edge_nodes):
    """Replace all edge_node rows with the supplied EdgeNode objects."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM edge_node")
        cur.executemany(
            "INSERT INTO edge_node (node_id, cpu_frequency) VALUES (%s, %s)",
            [(n.node_id, n.cpu_frequency) for n in edge_nodes],
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()


def seed_cloud_server(cloud):
    """Replace the single cloud_server row with the supplied CloudServer object."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM cloud_server")
        cur.execute(
            "INSERT INTO cloud_server (server_id, cpu_frequency) VALUES (%s, %s)",
            [0, cloud.cpu_frequency],
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()


# ── Load functions (reconstruct Python objects from DB) ────────────────────────

def load_cameras():
    """Return a list of Camera objects loaded from MonetDB."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT camera_id, frame_rate FROM camera ORDER BY camera_id")
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return [Camera(r[0], r[1]) for r in rows]


def load_edge_nodes():
    """Return a list of fresh EdgeNode objects loaded from MonetDB."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT node_id, cpu_frequency FROM edge_node ORDER BY node_id")
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return [EdgeNode(r[0], r[1]) for r in rows]


def load_cloud_server():
    """Return a CloudServer object loaded from MonetDB."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT cpu_frequency FROM cloud_server LIMIT 1")
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    if row is None:
        raise RuntimeError("No cloud_server record found in MonetDB.")
    return CloudServer(row[0])


# ── Simulation run management ──────────────────────────────────────────────────

def create_simulation_run(strategy: str, num_steps: int) -> int:
    """
    Insert a new simulation_run record and return its auto-assigned ID.
    IDs are generated as MAX(existing)+1 — safe for single-process use.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT COALESCE(MAX(simulation_id), 0) FROM simulation_run")
        sim_id = cur.fetchone()[0] + 1
        cur.execute(
            "INSERT INTO simulation_run (simulation_id, strategy, num_steps)"
            " VALUES (%s, %s, %s)",
            [sim_id, strategy, num_steps],
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()
    return sim_id


# ── Result persistence ─────────────────────────────────────────────────────────

def persist_tasks(sim_id: int, completed_tasks: list):
    """Bulk-insert all completed Task objects for a simulation run."""
    if not completed_tasks:
        return
    conn = get_connection()
    cur = conn.cursor()
    try:
        rows = [
            (
                t.task_id,
                sim_id,
                t.camera_id,
                t.assigned_node_id,
                t.assigned_cloud,
                t.data_size,
                t.compute_cycles,
                t.priority,
                t.arrival_time,
                t.deadline,
                t.transmission_delay,
                t.queue_delay,
                t.execution_time,
                t.energy,
                t.deadline_met,
                t.start_time,
                t.end_time,
            )
            for t in completed_tasks
        ]
        cur.executemany(
            """
            INSERT INTO task
              (task_id, simulation_id, camera_id, assigned_node_id, assigned_cloud,
               data_size, compute_cycles, priority, arrival_time, deadline,
               transmission_delay, queue_delay, execution_time, energy,
               deadline_met, start_time, end_time)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            rows,
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()


def persist_metrics(
    sim_id: int,
    task_count: int,
    results: dict,
):
    """Insert a metrics_result row for the completed simulation run."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT COALESCE(MAX(metrics_id), 0) FROM metrics_result"
        )
        metrics_id = cur.fetchone()[0] + 1
        cur.execute(
            """
            INSERT INTO metrics_result
              (metrics_id, simulation_id, task_count,
               avg_latency, high_priority_avg_latency, avg_completion_time,
               avg_energy, total_energy, success_rate, high_priority_success_rate,
               edge_usage, cloud_usage, load_imbalance)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [
                metrics_id,
                sim_id,
                task_count,
                results["avg_latency"],
                results["high_priority_avg_latency"],
                results["avg_completion_time"],
                results["avg_energy"],
                results["total_energy"],
                results["success_rate"],
                results["high_priority_success_rate"],
                results["edge_usage"],
                results["cloud_usage"],
                results["load_imbalance"],
            ],
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()
