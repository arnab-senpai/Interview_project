def compact(orders):
    write = 0
    for read in range(len(orders)):
        if orders[read] != 0:
            orders[write] = orders[read]
            write += 1
    for k in range(write, len(orders)):
        orders[k] = 0
    return write
