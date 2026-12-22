def server_for(points, place):
    low, high = 0, len(points)
    while low < high:
        i = (low + high) // 2
        if points[i][0] < place:
            low = i + 1
        else:
            high = i
    i = low % len(points)
    return points[i][1]


def add_server(points, server, copies):
    points = list(points)
    for n in range(copies):
        points.append([place_of(f"{server} {n}"), server])
    return sorted(points)
