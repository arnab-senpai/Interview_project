def days_until_busier(orders):
    answer = [0] * len(orders)
    waiting = []   # days without an answer, newest on top
    for i, x in enumerate(orders):
        while waiting and orders[waiting[-1]] < x:
            day = waiting.pop()
            answer[day] = i - day
        waiting.append(i)
    return answer
