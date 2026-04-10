import random
from network import camera_to_edge_delay, edge_to_cloud_delay

def estimate_latency(task, node, delay):
    transmission_time = task.data_size / (10 * 10**6)
    processing_time = task.compute_cycles / node.cpu_frequency
    queue_delay = len(node.queue) * 0.001
    return transmission_time + processing_time + queue_delay + delay


def estimate_energy(task):
    return 0.5 * (task.data_size / (10 * 10**6))


def paeo_offloading(task, edge_nodes, cloud):

    alpha = 1.0
    beta = 0.5
    gamma = 0.8
    delta = 2.0

    best_score = float("inf")
    best_node = None

    for node in edge_nodes:

        delay = camera_to_edge_delay()
        latency = estimate_latency(task, node, delay)
        energy = estimate_energy(task)
        load = len(node.queue)

        score = alpha * latency + beta * energy + gamma * load - delta * task.priority

        if score < best_score:
            best_score = score
            best_node = node

    cloud_delay = edge_to_cloud_delay()

    cloud_latency = (
        task.data_size / (10 * 10**6)
        + task.compute_cycles / cloud.cpu_frequency
        + cloud_delay
    )

    cloud_score = alpha * cloud_latency + beta * estimate_energy(task) - delta * task.priority

    if cloud_score < best_score:
        return cloud

    return best_node


def random_offloading(task, edge_nodes, cloud):
    return random.choice(edge_nodes + [cloud])


def greedy_offloading(task, edge_nodes, cloud):

    best_time = float("inf")
    best_node = None

    for node in edge_nodes:
        delay = camera_to_edge_delay()
        time = task.compute_cycles / node.cpu_frequency + delay

        if time < best_time:
            best_time = time
            best_node = node

    cloud_time = task.compute_cycles / cloud.cpu_frequency + edge_to_cloud_delay()

    if cloud_time < best_time:
        return cloud

    return best_node


def choose_node(task, edge_nodes, cloud, strategy):

    if strategy == "paeo":
        return paeo_offloading(task, edge_nodes, cloud)

    elif strategy == "random":
        return random_offloading(task, edge_nodes, cloud)

    elif strategy == "greedy":
        return greedy_offloading(task, edge_nodes, cloud)

    else:
        raise ValueError("Unknown strategy")