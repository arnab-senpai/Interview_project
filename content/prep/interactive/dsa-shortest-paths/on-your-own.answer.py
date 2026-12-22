from heapq import heappop, heappush


def easiest_way(heights):
    rows, cols = len(heights), len(heights[0])
    done = set()
    heap = [(0, 0, 0)]
    while heap:
        hardest, r, c = heappop(heap)
        if (r, c) == (rows - 1, cols - 1):
            return hardest
        if (r, c) in done:
            continue
        done.add((r, c))
        for y, x in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= y < rows and 0 <= x < cols and (y, x) not in done:
                step = abs(heights[y][x] - heights[r][c])
                heappush(heap, (max(hardest, step), y, x))
