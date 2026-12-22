def drop_orders(stops, first=None):
    first = first or {}
    out = []
    path = []

    def go():
        if len(path) == len(stops):
            out.append(path.copy())
            return
        for stop in stops:
            if stop in path:
                continue
            if stop in first and first[stop] not in path:
                continue
            path.append(stop)
            go()
            path.pop()

    go()
    return out
