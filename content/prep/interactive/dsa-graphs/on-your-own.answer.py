from collections import deque


def fewest_changes(start, goal, words):
    allowed = set(words)
    steps = {start: 0}
    queue = deque([start])
    while queue:
        word = queue.popleft()
        if word == goal:
            return steps[word]
        for k in range(len(word)):
            for letter in "abcdefghijklmnopqrstuvwxyz":
                other = word[:k] + letter + word[k + 1:]
                if other in allowed and other not in steps:
                    steps[other] = steps[word] + 1
                    queue.append(other)
    return -1
