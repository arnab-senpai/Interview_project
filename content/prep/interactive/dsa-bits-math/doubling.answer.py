def power(x, n):
    if n < 0:
        x, n = 1 / x, -n
    result = 1
    while n > 0:
        if n & 1:
            result *= x
        x *= x
        n >>= 1
    return result
