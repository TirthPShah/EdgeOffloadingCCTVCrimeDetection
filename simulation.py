from algorithms import choose_node, estimate_transmission_delay
from metrics import Metrics
from network import camera_to_edge_delay, edge_to_cloud_delay


class Simulation:
    def __init__(self, cameras, edge_nodes, cloud, strategy):
        self.cameras = cameras
        self.edge_nodes = edge_nodes
        self.cloud = cloud
        self.strategy = strategy
        self.task_id = 0
        self.metrics = Metrics(edge_node_ids=[node.node_id for node in edge_nodes])
        self.completed_tasks = []   # accumulated for DB persistence

    def _transmission_delay(self, task, assigned_cloud):
        network_delay = edge_to_cloud_delay() if assigned_cloud else camera_to_edge_delay()
        return estimate_transmission_delay(task, network_delay)

    def run(self, steps):

        current_time = 0

        for step in range(steps):
            print(f"    Step {step + 1}/{steps} | time={current_time:.3f}s | tasks_completed={len(self.completed_tasks)}", flush=True)

            for cam in self.cameras:

                task = cam.generate_task(self.task_id, arrival_time=current_time)
                self.task_id += 1

                node = choose_node(task, self.edge_nodes, self.cloud, self.strategy)

                if hasattr(node, "add_task"):
                    # EdgeNode path
                    task.assigned_node_id = node.node_id
                    task.assigned_cloud = False
                    transmission_delay = self._transmission_delay(task, assigned_cloud=False)
                    node.add_task(task)
                    completed_task = node.process_task(current_time, transmission_delay)
                else:
                    # CloudServer path
                    task.assigned_node_id = None
                    task.assigned_cloud = True
                    transmission_delay = self._transmission_delay(task, assigned_cloud=True)
                    completed_task = node.process_task(task, current_time, transmission_delay)

                if completed_task:
                    self.metrics.record(completed_task)
                    self.completed_tasks.append(completed_task)

            current_time += 0.01

        return self.metrics.get_results()
