def zones(city):
    seen = set()
    sizes = []
    for r0 in range(len(city)):
        for c0 in range(len(city[0])):
            if city[r0][c0] == "1" and (r0, c0) not in seen:
                pass
    return sizes
