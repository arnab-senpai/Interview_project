def can_cut(text, menu):
    ok = [True]
    for end in range(1, len(text) + 1):
        found = False
        for start in range(end):
            if ok[start] and text[start:end] in menu:
                found = True
        ok.append(found)
    return ok[-1]


def count_cuts(text, menu):
    ways = [1]
    for end in range(1, len(text) + 1):
        total = 0
        for start in range(end):
            if text[start:end] in menu:
                total += ways[start]
        ways.append(total)
    return ways[-1]
