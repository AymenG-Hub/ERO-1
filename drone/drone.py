import time
import os
import osmnx as ox
import networkx as nx
import matplotlib.pyplot as plt
from math import inf

start_time = time.time()

place = "Montreal"
graphpath = "./graphs/" + place + ".graphml"


if os.path.exists(graphpath):
    print("Loading graph from file")
    G = ox.load_graphml(graphpath)
else:
    print("Downloading graph")
    G = ox.graph_from_place(place, network_type="drive")
    ox.save_graphml(G, graphpath)

print("Making graph undirected")
G_undirected = G.to_undirected()
print("Calculating total distance")
total_distance = sum([data["length"] for u, v, data in G_undirected.edges(data=True)])
print("Total distance : ", total_distance)


def pop_element(L, x):
    for i in range(len(L)):
        if L[i] == x:
            L.pop(i)
            return L
    return L


def my_eulerize(G):
    if not nx.is_connected(G):
        raise nx.NetworkXError("G is not connected")
    odd_degree_nodes = [n for n, d in G.degree() if d % 2 == 0]
    print("Finished getting all odd degree nodes")
    G = nx.MultiGraph(G)
    if len(odd_degree_nodes) == 0:
        return G
    print(len(odd_degree_nodes))
    L = []
    seen = []
    for x, y in G.edges():
        if x in odd_degree_nodes and y in odd_degree_nodes:
            if x not in seen and y not in seen:
                seen.append(x)
                seen.append(y)
                L.append((x, y))
    print("Finished getting all near nodes")
    print(len(L))
    for x, y in L:
        G.add_edge(x, y)
        odd_degree_nodes = pop_element(odd_degree_nodes, x)
        odd_degree_nodes = pop_element(odd_degree_nodes, y)
    print(len(odd_degree_nodes))
    while len(odd_degree_nodes) > 1:
        begin = odd_degree_nodes.pop()
        true_path = None
        true_path_length = inf
        for j in range(len(odd_degree_nodes)):
            end = odd_degree_nodes[j]
            path = nx.shortest_path(G, source=begin, target=end)
            path_length = nx.shortest_path_length(G, source=begin, target=end)
            if true_path_length > path_length:
                true_path = path
                true_path_length = path_length
                index = j
        for j in range(len(true_path) - 1):
            x, y = true_path[j], true_path[j + 1]
            G.add_edge(x, y)
        odd_degree_nodes.pop(index)
        print(len(odd_degree_nodes))
    return G


def my_eulerize2(G):
    drone_distance = total_distance
    if not nx.is_connected(G):
        raise nx.NetworkXError("G is not connected")
    odd_degree_nodes = [n for n, d in G.degree() if d % 2 == 1]
    print("Finished getting all odd degree nodes")
    G = nx.MultiGraph(G)
    if len(odd_degree_nodes) == 0:
        return G
    print(len(odd_degree_nodes))
    """
    L = []
    for x, y in G.edges():
        if x in odd_degree_nodes and y in odd_degree_nodes:
            L.append((x, y))
    print("Finished getting all near nodes")
    print(len(L))
    to_keep = find_even_occurrences(L)
    print(to_keep)
    for x, y in L:
        G.add_edge(x, y)
        if x not in to_keep:
            odd_degree_nodes = pop_element(odd_degree_nodes, x)
        if y not in to_keep:
            odd_degree_nodes = pop_element(odd_degree_nodes, y)
    print(len(odd_degree_nodes))
    """
    while len(odd_degree_nodes) > 1:
        begin = odd_degree_nodes.pop()
        end = odd_degree_nodes.pop()
        path = nx.shortest_path(G, source=begin, target=end)
        for j in range(len(path) - 1):
            x, y = path[j], path[j + 1]
            G.add_edge(x, y)
    if len(odd_degree_nodes) > 0:
        x = odd_degree_nodes.pop()
        G.add_edge(x, x)
    return G


# Check if Eulerized graph exists
eulerized_graphpath = "./graphs/" + place + " eulerized.graphml"
if os.path.exists(eulerized_graphpath):
    print("Loading Eulerized graph from file")
    G_eulerian = ox.load_graphml(eulerized_graphpath)
else:
    print("Making graph Eulerian")
    G_eulerian = my_eulerize2(G_undirected)
    # ox.save_graphml(G_eulerian, eulerized_graphpath)

print("Finding drone path")
drone_path = list(nx.eulerian_circuit(G_eulerian))

drone_distance = 0
for i in range(len(drone_path)):
    x, y = drone_path[i][0], drone_path[i][1]
    drone_distance += G_undirected.edges[x, y, 0]["length"]

end_time = time.time()

print("Execution duration:", end_time - start_time)
print("Drone distance : ", drone_distance)
print("Total distance : ", total_distance)
print("Efficiency rate : ", drone_distance / total_distance)
print("Prix = ", 100 + (drone_distance / 100000))

"""
print("Generate the subgraph for the drone path")
nodes = [node for edge in drone_path for node in edge]
G_path = G.subgraph(nodes)

print("Plot the drone path")
fig, ax = ox.plot_graph(G_path, show=False, close=False)

print("Add the nodes from the drone path")
for node in nodes:
    x, y = G.nodes[node]["x"], G.nodes[node]["y"]
    ax.scatter(x, y, c="b")

# Show the plot
plt.show()
"""
