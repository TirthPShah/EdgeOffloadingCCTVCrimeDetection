import matplotlib.pyplot as plt

import db
from camera import Camera
from edge_node import EdgeNode
from cloud import CloudServer
from simulation import Simulation


STRATEGIES = ["paeo", "greedy", "random", "all_edge", "all_cloud"]

STRATEGY_LABELS = {
    "paeo": "PAEO",
    "greedy": "Greedy",
    "random": "Random",
    "all_edge": "ALL_EDGE",
    "all_cloud": "ALL_CLOUD",
}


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

    for strategy in STRATEGIES:
        print(f"\n  --- Strategy: {STRATEGY_LABELS[strategy]} ---")

        # Load fresh node/cloud objects from DB so each run starts with an
        # empty queue and unmodified state.
        edge_nodes_run = db.load_edge_nodes()
        cloud_run      = db.load_cloud_server()
        print(f"  [6] Loaded {len(edge_nodes_run)} edge node(s) and cloud server from MonetDB.")

        # ── 4. Register this simulation run in MonetDB ────────────────────────
        sim_id = db.create_simulation_run(strategy, num_steps=50)
        print(f"  [7] Registered simulation run in MonetDB (sim_id={sim_id}, strategy={strategy}).")

        sim = Simulation(cameras, edge_nodes_run, cloud_run, strategy)
        strategy_results = sim.run(50)
        print(
            "  [8] Simulation complete - "
            f"avg_latency={strategy_results['avg_latency']:.6f}s, "
            f"avg_completion_time={strategy_results['avg_completion_time']:.6f}s, "
            f"avg_energy={strategy_results['avg_energy']:.2f}, "
            f"success_rate={strategy_results['success_rate']:.2f}%, "
            "high_priority_success_rate="
            f"{strategy_results['high_priority_success_rate']:.2f}%, "
            f"edge_usage={strategy_results['edge_usage']:.2f}, "
            f"cloud_usage={strategy_results['cloud_usage']:.2f}, "
            f"load_imbalance={strategy_results['load_imbalance']:.2f}"
        )

        # ── 5. Persist results back to MonetDB ────────────────────────────────
        db.persist_tasks(sim_id, sim.completed_tasks)
        print(f"  [9] Persisted {len(sim.completed_tasks)} completed task(s) to MonetDB.")
        db.persist_metrics(
            sim_id,
            sim.metrics.task_count,
            strategy_results,
        )
        print(f"  [10] Persisted metrics to MonetDB (task_count={sim.metrics.task_count}).")

        results[strategy] = strategy_results

    return results


def plot_metric(camera_sizes, metric_series, metric_key, ylabel, title):
    plt.figure()
    for strategy in STRATEGIES:
        plt.plot(
            camera_sizes,
            metric_series[strategy][metric_key],
            label=STRATEGY_LABELS[strategy],
        )
    plt.xlabel("Number of Cameras")
    plt.ylabel(ylabel)
    plt.legend()
    plt.title(title)
    plt.show()


def main():
    # Create schema once at startup (no-op if tables already exist).
    print("[INIT] Connecting to MonetDB and ensuring schema exists...")
    db.create_schema()
    print("[INIT] Schema ready.")

    camera_sizes = [10, 20, 50, 100]

    metric_series = {
        strategy: {
            "avg_latency": [],
            "high_priority_avg_latency": [],
            "avg_completion_time": [],
            "avg_energy": [],
            "success_rate": [],
            "edge_usage": [],
            "cloud_usage": [],
            "load_imbalance": [],
        }
        for strategy in STRATEGIES
    }

    for size in camera_sizes:
        print(f"\n[MAIN] Starting experiment for {size} cameras...")
        results = run_experiment(size)
        print(f"[MAIN] Experiment for {size} cameras finished.")
        for strategy in STRATEGIES:
            strategy_results = results[strategy]
            print(
                f"       {STRATEGY_LABELS[strategy]}: "
                f"avg_latency={strategy_results['avg_latency']:.6f}s  "
                f"avg_completion_time={strategy_results['avg_completion_time']:.6f}s  "
                f"avg_energy={strategy_results['avg_energy']:.2f}  "
                f"success_rate={strategy_results['success_rate']:.2f}%  "
                "high_priority_success_rate="
                f"{strategy_results['high_priority_success_rate']:.2f}%  "
                f"edge_usage={strategy_results['edge_usage']:.2f}  "
                f"cloud_usage={strategy_results['cloud_usage']:.2f}  "
                f"load_imbalance={strategy_results['load_imbalance']:.2f}"
            )

            for metric_key in metric_series[strategy]:
                metric_series[strategy][metric_key].append(strategy_results[metric_key])

    plot_metric(
        camera_sizes,
        metric_series,
        "avg_latency",
        "Average Latency",
        "Latency vs Cameras",
    )
    plot_metric(
        camera_sizes,
        metric_series,
        "high_priority_avg_latency",
        "Critical Task Latency",
        "Critical Task Latency",
    )
    plot_metric(
        camera_sizes,
        metric_series,
        "avg_energy",
        "Average Energy",
        "Energy vs Cameras",
    )
    plot_metric(
        camera_sizes,
        metric_series,
        "success_rate",
        "Success Rate (%)",
        "Success Rate vs Cameras",
    )
    plot_metric(
        camera_sizes,
        metric_series,
        "avg_completion_time",
        "Average Completion Time",
        "Completion Time vs Cameras",
    )
    plot_metric(
        camera_sizes,
        metric_series,
        "edge_usage",
        "Edge Usage Ratio",
        "Edge Usage vs Cameras",
    )
    plot_metric(
        camera_sizes,
        metric_series,
        "cloud_usage",
        "Cloud Usage Ratio",
        "Cloud Usage vs Cameras",
    )
    plot_metric(
        camera_sizes,
        metric_series,
        "load_imbalance",
        "Load Imbalance",
        "Load Imbalance vs Cameras",
    )


if __name__ == "__main__":
    main()
