
# Projet ERO1: déneigeons Montréal

<br>
  

## Installation des packages

```pip install -r requirements.txt```

  
## Drone

Pour interagir avec le code, exécutez le script `drone.sh`

### Descriptif des fonctions principales

`my_eulerize(G)`

1. Entrée
    - _**G**: graph xml_

2. Sortie
    - _**G**: multi-graph eulerisé_

<br>

## Déneigeuses

Pour interagir avec le code, exécutez le script `deneigeuses.sh`

### Descriptif des fonctions principales

`find_paths( graph , nb , departure_node )`

1. Entrée
    - _**graph**: graph xml_
    - _**nb**: nombre de déneigeuses_
    - _**departure_node**: noeud de départ. Les valeurs vont de **0** à **len(edges)-1**_

2. Sortie
    - _**restricted_eulerized_graphs**: la liste des listes d'adjacence des subgraphs de chaque déneigeuse._ (Utiliser find_length pour convertir en longueur)


<br>

`eulerize_directed_graph( new_edges , new_arrivals , edges , arrivals , subgraph_nodes , visited )`


1. Entrée
    - _**new_edges, new_arrivals**:  vertices du graphe formatées par la fonction `convert_vertices`_
    - _**edges**: vertices du graphe initial_
    - _**arrivals**: noeuds d'arrivées du graphe initial_
    - _**subgraph_nodes**: noeud des sous-graphes (par exemple: `[ i for i in range(len(edges)) ]` )_
    - _**visited**:  noeuds visités ( par exemple: `[ True for _ in range(len(edges)) ]`)_

2. Sortie
    - Pas de sortie, les valeurs  variables d'entrées ont été changées.
  