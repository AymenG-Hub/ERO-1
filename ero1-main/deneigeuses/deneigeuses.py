import os
import sys
import osmnx as ox
import networkx as nx
from geopy.distance import geodesic
import time
import heapq
from math import *


def find_central_point(graph):
    nodes = list(graph.nodes)
    lat = 0
    long = 0
    n = 0
    for i in nodes:
        node = graph.nodes[i]
        y, x = (node["y"], node["x"])
        lat += y
        long += x
        n += 1

    return (lat / n, long / n)


def find_furthest_node(graph, center):
    nodes = list(graph.nodes)
    best_distance = 0
    best = None
    for i in nodes:
        node = graph.nodes[i]
        coords = (node["y"], node["x"])
        distance = geodesic(coords, center).meters
        if distance > best_distance:
            best_distance = distance
            best = node
    return best_distance, best


def find_nearest_node(graph, point):
    nodes = list(graph.nodes)
    best_distance = -1
    best = None
    for i in nodes:
        node = graph.nodes[i]
        coords = (node["y"], node["x"])
        distance = geodesic(coords, point).meters
        if best_distance == -1 or distance < best_distance:
            best_distance = distance
            best = i
    return best


def translate_point(lon, lat, distance, angle_rad):
    # Earth radius in meters
    earth_radius = 6371000

    # Convert latitude and longitude to radians
    lat_rad = radians(lat)
    lon_rad = radians(lon)

    # Calculate the new latitude
    new_lat_rad = asin(
        sin(lat_rad) * cos(distance / earth_radius)
        + cos(lat_rad) * sin(distance / earth_radius) * cos(angle_rad)
    )

    # Calculate the new longitude
    new_lon_rad = lon_rad + atan2(
        sin(angle_rad) * sin(distance / earth_radius) * cos(lat_rad),
        cos(distance / earth_radius) - sin(lat_rad) * sin(new_lat_rad),
    )

    # Convert the new latitude and longitude back to degrees
    new_lat = degrees(new_lat_rad)
    new_lon = degrees(new_lon_rad)

    return new_lon, new_lat


def find_circle(center_lat, center_long, radius, num_points):
    coordinates = []
    angle_increment = 2 * pi / num_points

    for i in range(num_points):
        angle = i * angle_increment
        dx = radius * cos(angle)
        dy = radius * sin(angle)

        new_lat = center_lat + (180 / pi) * (dy / 6378137)
        new_long = center_long + (180 / pi) * (
            dx / (6378137 * cos(radians(center_lat)))
        )

        coordinates.append((new_lat, new_long))

    return coordinates


def find_objectives(graph, nb):
    center = find_central_point(graph)
    radius, furthest = find_furthest_node(graph, center)

    circle = find_circle(center[0], center[1], radius, nb)
    objectives = []
    for point in circle:
        objectives.append(find_nearest_node(graph, point))
    return objectives


def find_total_distance(graph):
    total_distance = 0

    for a, b, c in G.edges(data=True):
        total_distance += c["length"]

    return total_distance


def convert_vertices(G):
    converter = {}
    reverse_converter = {}

    n = 0
    for i in G.nodes:
        converter[str(i)] = n
        reverse_converter[str(n)] = i
        n += 1

    # print(converter)

    edges = [[] for i in range(len(G.nodes))]
    arrivals = [[] for i in range(len(G.nodes))]

    for a, b, c in G.edges(data=True):
        x = converter[str(a)]
        y = converter[str(b)]
        edges[x].append((y, c["length"]))
        arrivals[y].append((x, c["length"]))

    return edges, arrivals, converter, reverse_converter


def cut_step(edges, visited, queues, done, length_target):
    while queues:
        actual_total, subgraph_nodes, border_nodes = queues.pop(0)
        if border_nodes == []:
            done.append((actual_total, subgraph_nodes, border_nodes))
            continue
        node = border_nodes.pop(0)
        while border_nodes and visited[node]:
            node = border_nodes.pop(0)
        if not visited[node]:
            visited[node] = True
            subgraph_nodes.append(node)
            for arrival, length in edges[node]:
                border_nodes.append(arrival)
                actual_total += length
        if actual_total >= length_target:
            done.append((actual_total, subgraph_nodes, border_nodes))
        else:
            queues.append((actual_total, subgraph_nodes, border_nodes))
    return done


def cut_step_two(edges, visited, queues, done):
    while queues:
        actual_total, subgraph_nodes, border_nodes = queues.pop(0)
        if border_nodes == []:
            done.append((actual_total, subgraph_nodes, border_nodes))
            continue
        node = border_nodes.pop(0)
        while border_nodes and visited[node]:
            node = border_nodes.pop(0)
        if not visited[node]:
            visited[node] = True
            subgraph_nodes.append(node)
            for arrival, length in edges[node]:
                border_nodes.append(arrival)
                actual_total += length
        queues.append((actual_total, subgraph_nodes, border_nodes))
    return done


def dijkstra(graph, start, targets):
    # Initialisation des distances à l'infini pour tous les sommets, sauf le point de départ
    distances = {vertex: float("inf") for vertex in range(len(graph))}
    distances[start] = 0

    # Création d'une file de priorité pour stocker les sommets à explorer
    priority_queue = [(0, start)]

    # Dictionnaire pour stocker les prédécesseurs de chaque sommet dans le chemin optimal
    predecessors = {}
    first = None

    while priority_queue:
        current_distance, current_vertex = heapq.heappop(priority_queue)

        # Si le sommet actuel est le sommet cible, on peut arrêter l'algorithme
        if current_vertex in targets:
            first = current_vertex
            break

        # Si la distance actuelle est supérieure à la distance déjà enregistrée, on passe au sommet suivant
        if current_distance > distances[current_vertex]:
            continue

        # Parcours des voisins du sommet actuel
        for neighbor, weight in graph[current_vertex]:
            distance = current_distance + weight

            # Si la nouvelle distance est plus courte, on met à jour la distance et le prédécesseur
            if distance < distances[neighbor]:
                distances[neighbor] = distance
                predecessors[neighbor] = current_vertex
                heapq.heappush(priority_queue, (distance, neighbor))

    # Reconstruction du chemin optimal à partir des prédécesseurs
    path = []
    current_vertex = first
    while current_vertex != start:
        if current_vertex not in predecessors:
            return None  # Pas de chemin trouvé
        path.insert(0, current_vertex)
        current_vertex = predecessors[current_vertex]
    path.insert(0, start)

    return distances[first] if distances[first] != float("inf") else None, path


### BEGIN


def dijkstra_seek_arrivals(graph, start, arrivals, new_arrivals, visited):
    distances = {vertex: float("inf") for vertex in range(len(graph))}
    distances[start] = 0
    target = -1

    priority_queue = [(0, start)]

    predecessors = {}

    iterations = 0

    while priority_queue and iterations < 10000:
        iterations += 1
        current_distance, current_vertex = heapq.heappop(priority_queue)
        if visited[current_vertex] and len(new_arrivals[current_vertex]) < len(
            graph[current_vertex]
        ):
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
    if iterations == 500:
        return None, None
    path = []
    current_vertex = target
    while current_vertex != start:
        if current_vertex not in predecessors:
            return None, None
        path.insert(0, current_vertex)
        current_vertex = predecessors[current_vertex]
    path.insert(0, start)
    return target, path


def dijkstra_seek_departures(graph, start, departures, new_departures, visited):
    distances = {vertex: float("inf") for vertex in range(len(graph))}
    distances[start] = 0
    target = -1

    priority_queue = [(0, start)]

    predecessors = {}

    iterations = 0

    while priority_queue and iterations < 10000:
        iterations += 1
        current_distance, current_vertex = heapq.heappop(priority_queue)

        if visited[current_vertex] and len(new_departures[current_vertex]) < len(
            graph[current_vertex]
        ):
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

    if iterations == 500:
        return None, None
    path = []
    current_vertex = target
    while current_vertex != start:
        if current_vertex not in predecessors:
            return None, None
        path.insert(0, current_vertex)
        current_vertex = predecessors[current_vertex]
    path.insert(0, start)

    return target, path


def find_couple(l, first):
    for a, b in l:
        if a == first:
            return a, b
    return None, None


def connect_departure(edges, arrivals, god_edges, path, n):
    for i in range(len(path) - 1):
        s = path[i + 1]  # start
        a = path[i]  # arrival
        for _ in range(n):
            a, length = find_couple(god_edges[s], a)
            edges[s].append((a, length))
            arrivals[a].append((s, length))


def connect_arrivals(edges, arrivals, god_edges, path, n):
    for i in range(len(path) - 1):
        a = path[i + 1]
        s = path[i]
        for _ in range(n):
            a, length = find_couple(god_edges[s], a)
            edges[s].append((a, length))
            arrivals[a].append((s, length))


def eulerize_directed_graph(
    new_edges, new_arrivals, edges, arrivals, subgraph_nodes, visited
):
    for i in subgraph_nodes:
        target, path = 0, None
        while target != None and len(new_edges[i]) > len(
            new_arrivals[i]
        ):  # i needs more arrivals
            target, path = dijkstra_seek_departures(
                arrivals, i, edges, new_edges, visited
            )
            if target != None:
                connect_departure(new_edges, new_arrivals, edges, path, 1)
        target, path = 0, None
        while target != None and len(new_edges[i]) < len(
            new_arrivals[i]
        ):  # i needs more departures
            target, path = dijkstra_seek_arrivals(
                edges, i, arrivals, new_arrivals, visited
            )
            if target != None:
                connect_arrivals(new_edges, new_arrivals, edges, path, 1)


### END


def make_restricted_eulerized_graph(edges, arrivals, subgraph_nodes, visited, nb_nodes):
    for i in subgraph_nodes:
        visited[i] = True

    new_edges = [[] for _ in range(nb_nodes)]
    new_arrivals = [[] for _ in range(nb_nodes)]

    appended = []

    for i in subgraph_nodes:
        for a, d in edges[i]:
            new_edges[i].append((a, d))
            new_arrivals[a].append((i, d))
            if not visited[a]:
                appended.append(a)  # On ajoute les noeuds d'arrivee pour euleriser

    new_subgraph_nodes = appended + subgraph_nodes  # appended must be before the others
    eulerize_directed_graph(
        new_edges, new_arrivals, edges, arrivals, new_subgraph_nodes, visited
    )

    for i in subgraph_nodes:  # We erase visited for the next function call
        visited[i] = False
    return new_edges


def add_round_trips(departure_node, subgraph_nodes, edges, arrivals, new_edges):
    distance, path = dijkstra(edges, departure_node, subgraph_nodes)
    if path == None:
        return
    for i in range(len(path) - 1):
        d = path[i]
        a = path[i + 1]
        new_edges[d].append(find_couple(edges[d], a))
    distance, path = dijkstra(arrivals, path[-1], [departure_node])
    for i in range(len(path) - 1):
        d = path[i]
        a = path[i + 1]
        new_edges[d].append(find_couple(edges[d], a))


def find_paths(graph, nb, departure_node):
    objectives = find_objectives(graph, nb)
    edges, arrivals, converter, reverse_converter = convert_vertices(graph)
    nb_nodes = len(edges)
    visited = [False for _ in range(nb_nodes)]
    queues = [(0, [], [converter[str(i)]]) for i in objectives]
    total_length = find_total_distance(graph)
    done = []
    cut_step(edges, visited, queues, done, total_length / nb)
    result = []
    cut_step_two(edges, visited, done, result)
    for i in range(nb_nodes):
        visited[i] = False

    restricted_eulerized_graphs = []
    for actual_total, subgraph_nodes, border_nodes in result:
        new_edges = make_restricted_eulerized_graph(
            edges, arrivals, subgraph_nodes, visited, nb_nodes
        )
        add_round_trips(departure_node, subgraph_nodes, edges, arrivals, new_edges)
        restricted_eulerized_graphs.append(new_edges)
    return restricted_eulerized_graphs

    # result = []
    # AT THE END : rounded_graphs = add_round_trips(0, result, edges, arrivals)


def find_unvisited_node(unvisited, cycle):
    for node in unvisited:
        if node in cycle:
            return node


def find_eulerian_cycle(graph, start_node):
    # Créer une copie du graphe pour éviter de le modifier
    graph_copy = [list(edges) for edges in graph]

    # Initialiser le cycle eulérien
    eulerian_cycle = [start_node]

    while graph_copy[start_node]:
        # Sélectionner le prochain voisin non visité
        next_edge = graph_copy[start_node].pop(0)
        while next_edge[0] == None and graph_copy[start_node]:
            next_edge = graph_copy[start_node].pop(0)
        if next_edge[0] == None:
            break
        next_node = next_edge[0]

        # Ajouter le prochain nœud au cycle eulérien
        eulerian_cycle.append(next_node)

        # Mettre à jour le nœud de départ
        start_node = next_node
        if start_node == None:
            print(next_edge)
            print(eulerian_cycle)

    # Trouver les nœuds avec des arêtes non visitées
    unvisited_nodes = [node for node in range(len(graph_copy)) if graph_copy[node]]

    while unvisited_nodes:
        # Sélectionner un nœud non visité comme nouveau point de départ
        start_node = find_unvisited_node(unvisited_nodes, eulerian_cycle)

        # Créer un sous-cycle eulérien à partir du nouveau point de départ
        sub_cycle = [start_node]

        while graph_copy[start_node]:
            next_edge = graph_copy[start_node].pop(0)
            while next_edge[0] == None and graph_copy[start_node]:
                next_edge = graph_copy[start_node].pop(0)
            if next_edge[0] == None:
                break
            next_node = next_edge[0]
            sub_cycle.append(next_node)
            start_node = next_node

        # Insérer le sous-cycle dans le cycle eulérien
        index = eulerian_cycle.index(sub_cycle[0])
        eulerian_cycle[index : index + 1] = sub_cycle

        # Mettre à jour les nœuds non visités
        unvisited_nodes = [node for node in range(len(graph_copy)) if graph_copy[node]]

    return eulerian_cycle


def find_length(edges):
    s = 0
    for l in edges:
        for a, length in l:
            if length != None:
                s += length
    return s


def calcule_cout_temps(distance, vehicle_type):
    distance = distance / 1000
    vehicule = {
        1: {
            "cout_fixe": 500,
            "cout/km": 1.1,
            "cout/hr": 1.1,
            "overtime": 1.3,
            "speed": 10,
        },
        2: {
            "cout_fixe": 800,
            "cout/km": 1.3,
            "cout/hr": 1.3,
            "overtime": 1.5,
            "speed": 20,
        },
    }
    sp = vehicule[vehicle_type]
    time = distance / sp["speed"]
    if time <= 8:
        cout = sp["cout_fixe"] + (distance * sp["cout/km"])
    else:
        cout = (
            sp["cout_fixe"] + (distance * sp["cout/km"]) + ((time - 8) * sp["overtime"])
        )
    return time, cout


places = [
    "Verdun, Montreal",
    "Outremont, Montreal",
    "Le Plateau-Mont-Royal, Montreal",
    "Rivière-des-Prairies-Pointe-aux-Trembles, Montreal",
    "Saint-Leonard, Montreal",
]

for place in places:
    print("Quartier traité : ", place, "\n")
    for j in range(1, len(sys.argv)):
        try:
            graphpath = "./graphs/" + place + ".graphml"
            if os.path.exists(graphpath):
                G = ox.load_graphml(graphpath)
            else:
                print("Downloadig graph")
                G = ox.graph_from_place(place)
                ox.save_graphml(G, graphpath)
            nb_deneigeuses = int(sys.argv[j])
            print("Nombre de déneigeuses : ", nb_deneigeuses)
            c = time.time()
            paths = find_paths(G, nb_deneigeuses, 0)
            lengths = [find_length(edge) for edge in paths]
            for i in range(len(lengths)):
                print("Longueur du chemin ", i + 1, " : ", int(lengths[i] / 1000), "km")
                temps1, cout1 = calcule_cout_temps(lengths[i], 1)
                temps2, cout2 = calcule_cout_temps(lengths[i], 2)
                print("Cout T1 : ", int(cout1), " Temps T1 : ", int(temps1))
                print("Cout T2 : ", int(cout2), " Temps T2 : ", int(temps2))
            print("Execution time : ", time.time() - c, "\n")
        except:
            pass
