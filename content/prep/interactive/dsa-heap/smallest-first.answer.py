def merge_cost(sizes):
    heap = list(sizes)
    cost = 0
    heapify(heap)
    while len(heap) > 1:
        a = heappop(heap)
        b = heappop(heap)
        cost += a + b
        heappush(heap, a + b)
    return cost
