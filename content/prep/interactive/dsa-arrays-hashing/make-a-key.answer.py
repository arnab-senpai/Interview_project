from collections import defaultdict


def group_codes(codes):
    groups = defaultdict(list)   # key -> the codes that share it
    for i, code in enumerate(codes):
        key = "".join(ch for ch in code.lower() if ch.isalnum())
        groups[key].append(code)
    return list(groups.values())
