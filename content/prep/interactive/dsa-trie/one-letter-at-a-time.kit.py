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


def build(*names):
    """A trie, made with your add."""
    root = Node()
    for name in names:
        add(root, name)
    return root


def words(node, start=""):
    """All words in a trie, sorted."""
    found = [start] if node.end else []
    for letter in sorted(node.kids):
        found += words(node.kids[letter], start + letter)
    return found
