def busy_spans(orders):
    spans = []
    busier = []   # earlier days that nothing after them has reached
    for i, x in enumerate(orders):
        while busier and orders[busier[-1]] <= x:
            busier.pop()
        spans.append(i - busier[-1] if busier else i + 1)
        busier.append(i)
    return spans
