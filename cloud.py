class CloudServer:
    def __init__(self, cpu_frequency):
        self.cpu_frequency = cpu_frequency

    def process_task(self, task, current_time):

        processing_time = task.compute_cycles / self.cpu_frequency
        task.start_time = current_time
        task.end_time = current_time + processing_time

        return task
    
