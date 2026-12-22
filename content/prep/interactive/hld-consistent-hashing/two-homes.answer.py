def homes(points, place, count, down=()):
    found = []
    i = first_after(points, place)
    for _ in range(len(points)):
        if len(found) == count:
            break
        server = points[i][1]
        if server not in found and server not in down:
            found.append(server)
        i = (i + 1) % len(points)
    return found
