def medians(times):
    low = []     # the smaller half, each with a minus
    high = []    # the larger half
    out = []
    for t in times:
        heappush(low, -t)
        heappush(high, -heappop(low))
        if len(high) > len(low):
            heappush(low, -heappop(high))
        if len(low) > len(high):
            out.append(-low[0])
        else:
            out.append((-low[0] + high[0]) / 2)
    return out
