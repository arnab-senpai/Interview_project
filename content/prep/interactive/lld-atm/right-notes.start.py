def plan(notes, amount):
    """notes is {note: how many}. Returns the same kind, or None."""
    used = {}
    for note in sorted(notes, reverse=True):
        while amount >= note and notes[note] > 0:
            notes[note] -= 1
            amount -= note
            used[note] = used.get(note, 0) + 1
    return used
