from config import CLOUD_ENERGY_FACTOR, NETWORK_COST


class CloudServer:
    def __init__(self, cpu_frequency):
        self.cpu_frequency = cpu_frequency
        self.available_time = 0

    def process_task(self, task, current_time, transmission_delay=0):

        arrival_at_cloud = current_time + transmission_delay
        task.execution_time = task.compute_cycles / self.cpu_frequency
        task.queue_delay = max(0, self.available_time - arrival_at_cloud)
        task.transmission_delay = transmission_delay
        task.start_time = arrival_at_cloud + task.queue_delay
        task.end_time = task.start_time + task.execution_time
        task.energy = task.compute_cycles * CLOUD_ENERGY_FACTOR + NETWORK_COST
        task.deadline_met = task.end_time <= task.deadline

        self.available_time = task.end_time

        return task
