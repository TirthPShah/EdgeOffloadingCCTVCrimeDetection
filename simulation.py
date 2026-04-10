from algorithms import choose_node
from metrics import Metrics


class Simulation:
    def __init__(self, cameras, edge_nodes, cloud, strategy):
        self.cameras = cameras
        self.edge_nodes = edge_nodes
        self.cloud = cloud
        self.strategy = strategy
        self.task_id = 0
        self.metrics = Metrics()
        self.completed_tasks = []   # accumulated for DB persistence

    def run(self, steps):

        current_time = 0

        for step in range(steps):
            print(f"    Step {step + 1}/{steps} | time={current_time:.3f}s | tasks_completed={len(self.completed_tasks)}", flush=True)

            for cam in self.cameras:

                task = cam.generate_task(self.task_id)
                self.task_id += 1

                node = choose_node(task, self.edge_nodes, self.cloud, self.strategy)

                if hasattr(node, "add_task"):
                    # EdgeNode path
                    task.assigned_node_id = node.node_id
                    task.assigned_cloud = False
                    node.add_task(task)
                    completed_task = node.process_task(current_time)
                else:
                    # CloudServer path
                    task.assigned_node_id = None
                    task.assigned_cloud = True
                    completed_task = node.process_task(task, current_time)

                if completed_task:
                    self.metrics.record(completed_task)
                    self.completed_tasks.append(completed_task)

            current_time += 0.01

        return self.metrics.get_results()