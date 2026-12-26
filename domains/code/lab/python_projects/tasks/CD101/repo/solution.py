from bisect import bisect_left, bisect_right

def find(values, target):
    matches = [i for i, v in enumerate(values) if v == target]
    return matches[len(matches) // 2] if matches else -1
