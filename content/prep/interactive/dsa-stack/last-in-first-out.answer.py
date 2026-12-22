PARTNER = {")": "(", "]": "[", "}": "{"}


def note_ok(note):
    waiting = []   # opening brackets that aren't closed yet
    for i, ch in enumerate(note):
        if ch in "([{":
            waiting.append(ch)
        elif ch in PARTNER:
            if not waiting or waiting.pop() != PARTNER[ch]:
                return False
    return not waiting
