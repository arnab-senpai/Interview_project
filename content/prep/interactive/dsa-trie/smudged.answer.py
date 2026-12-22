def matches(root, pattern):
    def go(node, i):
        if i == len(pattern):
            return node.end
        letter = pattern[i]
        if letter == ".":
            for kid in node.kids.values():
                if go(kid, i + 1):
                    return True
            return False
        if letter not in node.kids:
            return False
        return go(node.kids[letter], i + 1)

    return go(root, 0)
