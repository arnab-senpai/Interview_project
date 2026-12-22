def weave(head):
    if head is None:
        return None
    slow = fast = head
    while fast.next and fast.next.next:
        slow = slow.next
        fast = fast.next.next
    back, slow.next = slow.next, None
    turned = None
    while back:
        back.next, turned, back = turned, back, back.next
    front = head
    while turned:
        rest, more = front.next, turned.next
        front.next = turned
        turned.next = rest
        front, turned = rest, more
    return head
