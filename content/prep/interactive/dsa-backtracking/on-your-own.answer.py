def read_slip(text, menu):
    dishes = set(menu)
    out = []
    path = []

    def go(start):
        if start == len(text):
            out.append(path.copy())
            return
        for end in range(start + 1, len(text) + 1):
            piece = text[start:end]
            if piece in dishes:
                path.append(piece)
                go(end)
                path.pop()

    go(0)
    return out
