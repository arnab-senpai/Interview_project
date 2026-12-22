def can_arrive(power):
    far = 0
    for i, p in enumerate(power):
        if i > far:
            return False
        far = max(far, i + p)
    return True
