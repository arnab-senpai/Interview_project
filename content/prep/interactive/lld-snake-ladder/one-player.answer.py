def walk(board, rolls):
    """Returns the square on which the player stands in the end."""
    last = len(board) - 1
    at = 0
    for roll in rolls:
        if at + roll > last:
            continue
        at = board[at + roll]
    return at
