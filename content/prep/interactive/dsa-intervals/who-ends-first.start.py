def most_jobs(jobs):
    free = 0
    count = 0
    for start, end in sorted(jobs):
        if start >= free:
            count += 1
            free = end
    return count
