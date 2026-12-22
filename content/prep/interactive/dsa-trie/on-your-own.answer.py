class Node:
    def __init__(self):
        self.kids = {}
        self.names = 0       # how many names go through here


def short_codes(names):
    root = Node()
    for name in names:
        node = root
        for letter in name:
            node = node.kids.setdefault(letter, Node())
            node.names += 1

    def code(name):
        node = root
        for k, letter in enumerate(name):
            node = node.kids[letter]
            if node.names == 1:
                return name[:k + 1]
        return name

    return [code(name) for name in names]
