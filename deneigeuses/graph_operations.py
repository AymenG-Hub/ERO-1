import os
import osmnx as ox
import networkx as nx
import heapq

graphpath = "./graphs/montreal.graphml"
converter = {}
_Graph = {"edges": [[]], "arrivals": [[]]}


def get_ero_graph():
    return _Graph


def reset_ero():
    global _Graph, converter
    converter = {}
    _Graph = {"edges": [[]], "arrivals": [[]]}


def load_graph(location, net_type="drive"):
    global graphpath, converter, _Graph
    graphpath = "./graphs/" + location + ".graphml"

    if os.path.exists(graphpath):
        G = ox.load_graphml(graphpath)
    else:
        G = ox.graph_from_place(location, network_type=net_type)
        ox.save_graphml(G, graphpath)

    num_nodes = len(G.nodes)

    converter = {str(i): n for n, i in enumerate(G.nodes)}

    _Graph.edges = [[]] * num_nodes
    _Graph.arrivals = [[]] * num_nodes

    for a, b, c in G.edges(data=True):
        x = converter[str(a)]
        y = converter[str(b)]
        _Graph.edges[x].append((y, c["length"]))
        _Graph.arrivals[y].append((x, c["length"]))


def set_edges(graph_edges):
    global _Graph
    _Graph.edges = graph_edges


def get_edges():
    return _Graph.edges


def set_arrivals(graph_arrivals):
    global _Graph
    _Graph.arrivals = graph_arrivals


def get_arrivals():
    return _Graph.arrivals


def _dijkstra_seek_arrivals(graph, start, arrivals):
    distances = {vertex: float('inf') for vertex in range(len(graph))}
    distances[start] = 0
    target = -1

    priority_queue = [(0, start)]

    predecessors = {}

    while priority_queue:
        current_distance, current_vertex = heapq.heappop(priority_queue)

        if len(arrivals[current_vertex]) < len(graph[current_vertex]):
            target = current_vertex
            break

        if current_distance > distances[current_vertex]:
            continue

        for neighbor, weight in graph[current_vertex]:
            distance = current_distance + weight

            if distance < distances[neighbor]:
                distances[neighbor] = distance
                predecessors[neighbor] = current_vertex
                heapq.heappush(priority_queue, (distance, neighbor))
    path = []
    current_vertex = target
    while current_vertex != start:
        if current_vertex not in predecessors:
            return None
        path.insert(0, current_vertex)
        current_vertex = predecessors[current_vertex]
    path.insert(0, start)

    return target, path


def _dijkstra_seek_arrivals(graph, start, departures):
    distances = {vertex: float('inf') for vertex in range(len(graph))}
    distances[start] = 0
    target = -1

    priority_queue = [(0, start)]

    predecessors = {}

    while priority_queue:
        current_distance, current_vertex = heapq.heappop(priority_queue)

        if len(departures[current_vertex]) < len(graph[current_vertex]):
            print(current_vertex,
                  departures[current_vertex], graph[current_vertex])
            target = current_vertex
            break

        if current_distance > distances[current_vertex]:
            continue

        for neighbor, weight in graph[current_vertex]:
            distance = current_distance + weight

            if distance < distances[neighbor]:
                distances[neighbor] = distance
                predecessors[neighbor] = current_vertex
                heapq.heappush(priority_queue, (distance, neighbor))

    path = []
    current_vertex = target
    while current_vertex != start:
        if current_vertex not in predecessors:
            return None
        path.insert(0, current_vertex)
        current_vertex = predecessors[current_vertex]
    path.insert(0, start)

    return target, path


def _find_couple(l, first):
    for a, b in l:
        if a == first:
            return a, b
    return None, None


def _connect_departure(edges, arrivals, path, n):
    for i in range(len(path) - 1):
        s = path[i + 1]  # start
        a = path[i]  # arrival
        for _ in range(n):
            edges[s].append(_find_couple(edges[s], a))
            arrivals[a].append(_find_couple(arrivals[a], s))


def _connect_arrivals(edges, arrivals, path, n):

    for i in range(len(path) - 1):

        a = path[i + 1]  # start
        s = path[i]  # arrival

        for _ in range(n):

            edges[s].append(_find_couple(edges[s], a))
            arrivals[a].append(_find_couple(arrivals[a], s))


def eulerize_directed_graph():
    global _Graph

    for i in range(len(_Graph.edges)):

        target, path = 0, None

        # i needs more arrivals
        while target != -1 and len(_Graph.edges[i]) > len(_Graph.arrivals[i]):

            target, path = _dijkstra_seek_arrivals(
                _Graph.arrivals, i, _Graph.edges)

            if target != -1:
                _connect_departure(_Graph.edges, _Graph.arrivals, path, min(len(
                    _Graph.edges[i]) - len(_Graph.arrivals[i]), len(_Graph.arrivals[target]) - len(_Graph.edges[target])))

        target, path = 0, None

        # i needs more departures
        while target != -1 and len(_Graph.edges[i]) < len(_Graph.arrivals[i]):

            target, path = _dijkstra_seek_arrivals(
                _Graph.edges, i, _Graph.arrivals)

            if target != -1:
                _connect_arrivals(_Graph.edges, _Graph.arrivals, path, min(len(
                    _Graph.arrivals[i]) - len(_Graph.edges[i]), len(_Graph.edges[target]) - len(_Graph.arrivals[target])))
