from config import priority_factor


class Task:
    def __init__(
        self,
        task_id,
        data_size,
        compute_cycles,
        priority,
        camera_id=None,
        arrival_time=0,
    ):
        self.task_id = task_id
        self.data_size = data_size
        self.compute_cycles = compute_cycles
        self.priority = priority
        self.camera_id = camera_id          # set by Camera.generate_task
        self.arrival_time = arrival_time
        self.deadline = arrival_time + (compute_cycles / priority_factor(priority))
        self.assigned_node_id = None        # set by Simulation (edge node id)
        self.assigned_cloud = False         # set by Simulation (True for cloud)
        self.transmission_delay = 0
        self.queue_delay = 0
        self.execution_time = 0
        self.energy = 0
        self.deadline_met = False
        self.start_time = 0
        self.end_time = 0
