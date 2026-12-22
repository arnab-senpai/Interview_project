def most_jobs(jobs):
    free = 0
    count = 0
    for start, end in sorted(jobs, key=lambda job: job[1]):
        if start >= free:
            count += 1
            free = end
    return count
