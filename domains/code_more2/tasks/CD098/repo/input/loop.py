def total(values):
    n = 0
    for x in values:
        if x < 0: break
        if x > 0: n += x
    return n
