def rows(root):
    if root is None:
        return []
    out = []
    queue = deque([root])
    while queue:
        row = []
        for _ in range(len(queue)):
            area = queue.popleft()
            row.append(area.val)
            if area.left:
                queue.append(area.left)
            if area.right:
                queue.append(area.right)
        out.append(row)
    return out


def right_side(root):
    return [row[-1] for row in rows(root)]
