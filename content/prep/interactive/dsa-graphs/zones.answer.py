def zones(city):
    seen = set()
    sizes = []
    for r0 in range(len(city)):
        for c0 in range(len(city[0])):
            if city[r0][c0] == "1" and (r0, c0) not in seen:
                size = 0
                stack = [(r0, c0)]
                seen.add((r0, c0))
                while stack:
                    r, c = stack.pop()
                    size += 1
                    for dr, dc in STEPS:
                        nr, nc = r + dr, c + dc
                        if served(city, nr, nc) and (nr, nc) not in seen:
                            seen.add((nr, nc))
                            stack.append((nr, nc))
                sizes.append(size)
    return sizes
