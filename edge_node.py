class EdgeNode:
    def __init__(self, node_id, cpu_frequency):
        self.node_id = node_id
        self.cpu_frequency = cpu_frequency
        self.queue = []

    def add_task(self, task):
        self.queue.append(task)

    def process_task(self, current_time):

        if not self.queue:
            return None

        task = self.queue.pop(0)

        processing_time = task.compute_cycles / self.cpu_frequency
        task.start_time = current_time
        task.end_time = current_time + processing_time

        return task
