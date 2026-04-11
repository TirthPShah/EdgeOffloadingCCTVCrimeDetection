from config import HIGH_PRIORITY_THRESHOLD


class Metrics:
    def __init__(self):
        self.latencies = []
        self.high_priority_latencies = []
        self.energies = []
        self.deadline_results = []
        self.high_priority_deadline_results = []
        self.task_count = 0

    def record(self, task):

        latency = task.end_time - task.arrival_time
        high_priority = task.priority >= HIGH_PRIORITY_THRESHOLD

        self.latencies.append(latency)
        self.energies.append(task.energy)
        self.deadline_results.append(task.deadline_met)
        self.task_count += 1

        if high_priority:
            self.high_priority_latencies.append(latency)
            self.high_priority_deadline_results.append(task.deadline_met)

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

        return {
            "avg_latency": avg_latency,
            "high_priority_avg_latency": high_priority_latency,
            "avg_energy": avg_energy,
            "total_energy": total_energy,
            "success_rate": success_rate,
            "high_priority_success_rate": high_priority_success_rate,
        }
