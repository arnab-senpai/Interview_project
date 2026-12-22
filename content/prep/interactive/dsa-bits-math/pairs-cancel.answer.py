def stuck_payment(log):
    seen = 0
    for number in log:
        seen = seen ^ number
    return seen


def missing_ticket(tickets):
    seen = len(tickets)
    for i, ticket in enumerate(tickets):
        seen = seen ^ i ^ ticket
    return seen
