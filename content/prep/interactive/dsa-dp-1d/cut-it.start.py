def can_cut(text, menu):
    ok = [True]
    for end in range(1, len(text) + 1):
        ok.append(text[:end] in menu)
    return ok[-1]
