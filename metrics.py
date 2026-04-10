class Metrics:
    def __init__(self):
        self.latencies = []
        self.high_priority_latencies = []
        self.task_count = 0

    def record(self, task):

        latency = task.end_time - task.start_time
        self.latencies.append(latency)
        self.task_count += 1

        if task.priority >= 3:
            self.high_priority_latencies.append(latency)

    def get_results(self):

        avg_latency = sum(self.latencies) / len(self.latencies)

        high_priority_latency = (
            sum(self.high_priority_latencies) / len(self.high_priority_latencies)
            if self.high_priority_latencies else 0
        )

        return avg_latency, high_priority_latency