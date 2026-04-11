import random
from tasks import Task

class Camera:
    def __init__(self, camera_id, frame_rate):
        self.camera_id = camera_id
        self.frame_rate = frame_rate

    def generate_task(self, task_id, arrival_time=0):

        data_size = random.uniform(200000, 1000000)  # bytes
        compute_cycles = random.uniform(1e7, 2e9)

        r = random.random()
        if r < 0.98:
            priority = 1
        elif r < 0.995:
            priority = 2
        else:
            priority = 3

        return Task(
            task_id,
            data_size,
            compute_cycles,
            priority,
            camera_id=self.camera_id,
            arrival_time=arrival_time,
        )
