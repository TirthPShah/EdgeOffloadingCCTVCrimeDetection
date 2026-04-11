from config import EDGE_ENERGY_FACTOR


class EdgeNode:
    def __init__(self, node_id, cpu_frequency):
        self.node_id = node_id
        self.cpu_frequency = cpu_frequency
        self.queue = []
        self.available_time = 0

    def add_task(self, task):
        self.queue.append(task)

    def process_task(self, current_time, transmission_delay=0):

        if not self.queue:
            return None

        task = self.queue.pop(0)

        arrival_at_node = current_time + transmission_delay
        task.execution_time = task.compute_cycles / self.cpu_frequency
        task.queue_delay = max(0, self.available_time - arrival_at_node)
        task.transmission_delay = transmission_delay
        task.start_time = arrival_at_node + task.queue_delay
        task.end_time = task.start_time + task.execution_time
        task.energy = task.compute_cycles * EDGE_ENERGY_FACTOR
        task.deadline_met = task.end_time <= task.deadline

        self.available_time = task.end_time

        return task
