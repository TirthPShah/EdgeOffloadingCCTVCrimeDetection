import matplotlib.pyplot as plt

import db
from camera import Camera
from edge_node import EdgeNode
from cloud import CloudServer
from simulation import Simulation


def run_experiment(num_cameras):
    print(f"\n{'='*60}")
    print(f"  Experiment: {num_cameras} cameras")
    print(f"{'='*60}")

    # ── 1. Build base config objects ──────────────────────────────────────────
    cameras    = [Camera(i, 15) for i in range(num_cameras)]
    edge_nodes = [EdgeNode(i, 3e9) for i in range(5)]
    cloud      = CloudServer(10e9)
    print(f"[1] Built {len(cameras)} cameras, {len(edge_nodes)} edge nodes, 1 cloud server.")

    # ── 2. Seed configuration into MonetDB ────────────────────────────────────
    db.seed_cameras(cameras)
    print(f"[2] Seeded {len(cameras)} camera(s) into MonetDB.")
    db.seed_edge_nodes(edge_nodes)
    print(f"[3] Seeded {len(edge_nodes)} edge node(s) into MonetDB.")
    db.seed_cloud_server(cloud)
    print(f"[4] Seeded cloud server (cpu={cloud.cpu_frequency:.2e} Hz) into MonetDB.")

    # ── 3. Reload config objects from MonetDB (single source of truth) ────────
    cameras = db.load_cameras()
    print(f"[5] Loaded {len(cameras)} camera(s) from MonetDB.")

    results = {}

    for strategy in ["paeo", "random", "greedy"]:
        print(f"\n  --- Strategy: {strategy.upper()} ---")

        # Load fresh node/cloud objects from DB so each run starts with an
        # empty queue and unmodified state.
        edge_nodes_run = db.load_edge_nodes()
        cloud_run      = db.load_cloud_server()
        print(f"  [6] Loaded {len(edge_nodes_run)} edge node(s) and cloud server from MonetDB.")

        # ── 4. Register this simulation run in MonetDB ────────────────────────
        sim_id = db.create_simulation_run(strategy, num_steps=500)
        print(f"  [7] Registered simulation run in MonetDB (sim_id={sim_id}, strategy={strategy}).")

        sim = Simulation(cameras, edge_nodes_run, cloud_run, strategy)
        avg_lat, high_lat = sim.run(500)
        print(f"  [8] Simulation complete — avg_latency={avg_lat:.6f}s, high_priority_latency={high_lat:.6f}s")

        # ── 5. Persist results back to MonetDB ────────────────────────────────
        db.persist_tasks(sim_id, sim.completed_tasks)
        print(f"  [9] Persisted {len(sim.completed_tasks)} completed task(s) to MonetDB.")
        db.persist_metrics(
            sim_id,
            sim.metrics.task_count,
            avg_lat,
            high_lat,
        )
        print(f"  [10] Persisted metrics to MonetDB (task_count={sim.metrics.task_count}).")

        results[strategy] = (avg_lat, high_lat)

    return results


def main():
    # Create schema once at startup (no-op if tables already exist).
    print("[INIT] Connecting to MonetDB and ensuring schema exists...")
    db.create_schema()
    print("[INIT] Schema ready.")

    camera_sizes = [10, 20, 50, 100]

    paeo_lat   = []
    random_lat = []
    greedy_lat = []

    paeo_high   = []
    random_high = []
    greedy_high = []

    for size in camera_sizes:
        print(f"\n[MAIN] Starting experiment for {size} cameras...")
        results = run_experiment(size)
        print(f"[MAIN] Experiment for {size} cameras finished.")
        print(f"       PAEO:   avg={results['paeo'][0]:.6f}s  high={results['paeo'][1]:.6f}s")
        print(f"       Random: avg={results['random'][0]:.6f}s  high={results['random'][1]:.6f}s")
        print(f"       Greedy: avg={results['greedy'][0]:.6f}s  high={results['greedy'][1]:.6f}s")

        paeo_lat.append(results["paeo"][0])
        random_lat.append(results["random"][0])
        greedy_lat.append(results["greedy"][0])

        paeo_high.append(results["paeo"][1])
        random_high.append(results["random"][1])
        greedy_high.append(results["greedy"][1])

    # Plot Average Latency
    plt.figure()
    plt.plot(camera_sizes, paeo_lat,   label="PAEO")
    plt.plot(camera_sizes, random_lat, label="Random")
    plt.plot(camera_sizes, greedy_lat, label="Greedy")
    plt.xlabel("Number of Cameras")
    plt.ylabel("Average Latency")
    plt.legend()
    plt.title("Latency vs Cameras")
    plt.show()

    # Plot Critical Task Latency
    plt.figure()
    plt.plot(camera_sizes, paeo_high,   label="PAEO")
    plt.plot(camera_sizes, random_high, label="Random")
    plt.plot(camera_sizes, greedy_high, label="Greedy")
    plt.xlabel("Number of Cameras")
    plt.ylabel("Critical Task Latency")
    plt.legend()
    plt.title("Critical Task Latency")
    plt.show()


if __name__ == "__main__":
    main()