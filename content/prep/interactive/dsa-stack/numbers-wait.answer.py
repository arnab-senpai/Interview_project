def run_rule(tokens):
    stack = []   # numbers that wait for their sign
    for i, token in enumerate(tokens):
        if token in "+-*":
            right = stack.pop()
            left = stack.pop()
            if token == "+":
                stack.append(left + right)
            elif token == "-":
                stack.append(left - right)
            else:
                stack.append(left * right)
        else:
            stack.append(int(token))
    return stack[0]
