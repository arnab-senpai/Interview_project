def power(x, n):
    result = 1
    while n > 0:          # right, but a million rounds for a million weeks
        result *= x
        n -= 1
    return result
