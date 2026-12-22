def run_rule(tokens):
    stack = []   # numbers that wait for their sign
    for i, token in enumerate(tokens):
        if token in "+-*":
            pass  # take two numbers, put the result back
        else:
            pass  # a number waits

    return None
