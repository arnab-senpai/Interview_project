def cancel(head, order):
    dummy = Node("start", head)
    prev = dummy
    while prev.next:
        if prev.next.val == order:
            prev.next = prev.next.next
            break
        prev = prev.next
    return dummy.next
