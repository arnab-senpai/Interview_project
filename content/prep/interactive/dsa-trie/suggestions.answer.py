def suggest(root, typed, limit=3):
    out = []

    def go(node, word):
        if len(out) == limit:
            return
        if node.end:
            out.append(word)
        for letter in sorted(node.kids):
            go(node.kids[letter], word + letter)

    start = root
    for letter in typed:
        if letter not in start.kids:
            return []
        start = start.kids[letter]
    go(start, typed)
    return out
