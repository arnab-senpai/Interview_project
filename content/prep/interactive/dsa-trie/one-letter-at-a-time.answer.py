def add(root, word):
    node = root
    for letter in word:
        if letter not in node.kids:
            node.kids[letter] = Node()
        node = node.kids[letter]
    node.end = True


def has(root, word):
    node = root
    for letter in word:
        if letter not in node.kids:
            return False
        node = node.kids[letter]
    return node.end


def begins(root, typed):
    node = root
    for letter in typed:
        if letter not in node.kids:
            return False
        node = node.kids[letter]
    return True
