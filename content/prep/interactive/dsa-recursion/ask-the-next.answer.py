def count(person):
    """How many people are here, from this one to the end?"""
    if person is None:
        return 0
    return 1 + count(person.next)


def tallest(person):
    """The largest height, from this one to the end."""
    if person.next is None:
        return person.val
    behind = tallest(person.next)
    return max(person.val, behind)
