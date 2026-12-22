def homes(points, place, count, down=()):
    found = []
    i = first_after(points, place)
    while len(found) < count:
        found.append(points[i][1])
        i = (i + 1) % len(points)
    return found
