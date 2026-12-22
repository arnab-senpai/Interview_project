def plan(notes, amount):
    """notes is {note: how many}. Returns the same kind, or None."""
    if not notes:
        return {} if amount == 0 else None
    largest = max(notes)
    others = {note: n for note, n in notes.items() if note != largest}
    most = min(amount // largest, notes[largest])
    for count in range(most, -1, -1):
        rest = plan(others, amount - count * largest)
        if rest is not None:
            return {largest: count, **rest} if count else rest
    return None
