import graph_operations as gop

gop.load_graph('Bradshaw')

gop.eulerize_directed_graph()

print(gop.get_ero_graph())

gop.reset_ero()