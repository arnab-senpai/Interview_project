def walk(board, rolls):
    """Returns the square on which the player stands in the end."""
    at = 0
    for roll in rolls:
        at = at + roll
    return at
