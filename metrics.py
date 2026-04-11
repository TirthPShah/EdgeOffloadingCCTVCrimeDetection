from config import HIGH_PRIORITY_THRESHOLD


class Metrics:
    def __init__(self, edge_node_ids=None):
        self.latencies = []
        self.high_priority_latencies = []
        self.completion_times = []
        self.energies = []
        self.deadline_results = []
        self.high_priority_deadline_results = []
        self.edge_node_loads = {
            node_id: 0
            for node_id in (edge_node_ids or [])
        }
        self.tasks_on_edge = 0
        self.tasks_on_cloud = 0
        self.task_count = 0

    def record(self, task):

        latency = task.transmission_delay + task.queue_delay + task.execution_time
        completion_time = task.end_time - task.arrival_time
        high_priority = task.priority >= HIGH_PRIORITY_THRESHOLD

        self.latencies.append(latency)
        self.completion_times.append(completion_time)
        self.energies.append(task.energy)
        self.deadline_results.append(task.deadline_met)
        self.task_count += 1

        if task.assigned_cloud:
            self.tasks_on_cloud += 1
        else:
            self.tasks_on_edge += 1
            self.edge_node_loads.setdefault(task.assigned_node_id, 0)
            self.edge_node_loads[task.assigned_node_id] += 1

        if high_priority:
            self.high_priority_latencies.append(latency)
            self.high_priority_deadline_results.append(task.deadline_met)

    def _load_imbalance(self):
        loads = list(self.edge_node_loads.values())
        if not loads:
            return 0

        mean_load = sum(loads) / len(loads)
        return sum((load - mean_load) ** 2 for load in loads) / len(loads)

    def get_results(self):

        avg_latency = (
            sum(self.latencies) / len(self.latencies)
            if self.latencies else 0
        )

        high_priority_latency = (
            sum(self.high_priority_latencies) / len(self.high_priority_latencies)
            if self.high_priority_latencies else 0
        )

        total_energy = sum(self.energies)
        avg_energy = total_energy / len(self.energies) if self.energies else 0
        avg_completion_time = (
            sum(self.completion_times) / len(self.completion_times)
            if self.completion_times else 0
        )

        success_rate = (
            sum(self.deadline_results) / len(self.deadline_results) * 100
            if self.deadline_results else 0
        )

        high_priority_success_rate = (
            sum(self.high_priority_deadline_results)
            / len(self.high_priority_deadline_results)
            * 100
            if self.high_priority_deadline_results else 0
        )

        edge_usage = self.tasks_on_edge / self.task_count if self.task_count else 0
        cloud_usage = self.tasks_on_cloud / self.task_count if self.task_count else 0

        return {
            "avg_latency": avg_latency,
            "high_priority_avg_latency": high_priority_latency,
            "avg_completion_time": avg_completion_time,
            "avg_energy": avg_energy,
            "total_energy": total_energy,
            "success_rate": success_rate,
            "high_priority_success_rate": high_priority_success_rate,
            "edge_usage": edge_usage,
            "cloud_usage": cloud_usage,
            "load_imbalance": self._load_imbalance(),
        }
