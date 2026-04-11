import random
from config import CLOUD_ENERGY_FACTOR, EDGE_ENERGY_FACTOR, NETWORK_COST, TRANSMISSION_BANDWIDTH
from network import camera_to_edge_delay, edge_to_cloud_delay


def estimate_transmission_delay(task, network_delay):
    return task.data_size / TRANSMISSION_BANDWIDTH + network_delay


def estimate_queue_delay(task, node, transmission_delay=0):
    arrival_at_node = task.arrival_time + transmission_delay
    available_time = getattr(node, "available_time", arrival_at_node)
    return max(0, available_time - arrival_at_node)


def estimate_latency(task, node, delay):
    transmission_time = estimate_transmission_delay(task, delay)
    processing_time = task.compute_cycles / node.cpu_frequency
    queue_delay = estimate_queue_delay(task, node, transmission_time)
    return transmission_time + queue_delay + processing_time


def estimate_energy(task, assigned_cloud=False):
    if assigned_cloud:
        return task.compute_cycles * CLOUD_ENERGY_FACTOR + NETWORK_COST
    return task.compute_cycles * EDGE_ENERGY_FACTOR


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
        energy = estimate_energy(task, assigned_cloud=False)
        load = estimate_queue_delay(task, node)

        score = alpha * latency + beta * energy + gamma * load - delta * task.priority

        if score < best_score:
            best_score = score
            best_node = node

    cloud_delay = edge_to_cloud_delay()

    cloud_latency = estimate_latency(task, cloud, cloud_delay)

    cloud_score = (
        alpha * cloud_latency
        + beta * estimate_energy(task, assigned_cloud=True)
        - delta * task.priority
    )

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
        time = estimate_latency(task, node, delay)

        if time < best_time:
            best_time = time
            best_node = node

    cloud_time = estimate_latency(task, cloud, edge_to_cloud_delay())

    if cloud_time < best_time:
        return cloud

    return best_node


def all_edge_offloading(task, edge_nodes, cloud):
    if not edge_nodes:
        return cloud

    return min(
        edge_nodes,
        key=lambda node: (
            estimate_queue_delay(task, node),
            getattr(node, "node_id", 0),
        ),
    )


def all_cloud_offloading(task, edge_nodes, cloud):
    return cloud


def choose_node(task, edge_nodes, cloud, strategy):
    strategy = strategy.lower()

    if strategy == "paeo":
        return paeo_offloading(task, edge_nodes, cloud)

    elif strategy == "random":
        return random_offloading(task, edge_nodes, cloud)

    elif strategy == "greedy":
        return greedy_offloading(task, edge_nodes, cloud)

    elif strategy == "all_edge":
        return all_edge_offloading(task, edge_nodes, cloud)

    elif strategy == "all_cloud":
        return all_cloud_offloading(task, edge_nodes, cloud)

    else:
        raise ValueError("Unknown strategy")
