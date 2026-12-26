from math import hypot

def signed_x(a, b):
    return b[0] - a[0]

def distance(a, b):
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    return abs(dx) + abs(dy)
