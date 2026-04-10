import random

def camera_to_edge_delay():
    return random.uniform(0.005, 0.02)

def edge_to_cloud_delay():
    return random.uniform(0.04, 0.1)