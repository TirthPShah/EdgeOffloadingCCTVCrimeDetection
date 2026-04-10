class Task:
    def __init__(self, task_id, data_size, compute_cycles, priority, camera_id=None):
        self.task_id = task_id
        self.data_size = data_size
        self.compute_cycles = compute_cycles
        self.priority = priority
        self.camera_id = camera_id          # set by Camera.generate_task
        self.assigned_node_id = None        # set by Simulation (edge node id)
        self.assigned_cloud = False         # set by Simulation (True → cloud)
        self.start_time = 0
        self.end_time = 0