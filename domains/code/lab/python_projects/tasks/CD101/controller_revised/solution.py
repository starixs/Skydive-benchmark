from bisect import bisect_left, bisect_right

def find(values, target):
    i = bisect_right(values, target) - 1
    if 0 <= i < len(values) and values[i] == target:
        return i
    return -1
