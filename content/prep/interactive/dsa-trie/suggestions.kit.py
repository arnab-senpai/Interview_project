class Node:
    def __init__(self):
        self.kids = {}
        self.end = False


def ready(*names):
    """A finished trie."""
    root = Node()
    for name in names:
        node = root
        for letter in name:
            node = node.kids.setdefault(letter, Node())
        node.end = True
    return root
