def merge_logs(logs):
    heap = [(log[0], s, 0) for s, log in enumerate(logs) if log]
    heapify(heap)
    out = []
    while heap:
        time, s, i = heappop(heap)
        out.append(time)
        if i + 1 < len(logs[s]):
            heappush(heap, (logs[s][i + 1], s, i + 1))
    return out
