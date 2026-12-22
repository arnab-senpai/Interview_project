def reverse(head):
    prev = None
    cur = head
    while cur:
        nxt = cur.next
        cur.next = prev
        prev = cur
        cur = nxt
    return prev


def reverse_first(head, k):
    prev = None
    cur = head
    while cur and k:
        nxt = cur.next
        cur.next = prev
        prev = cur
        cur = nxt
        k -= 1
    if head:
        head.next = cur
    return prev
