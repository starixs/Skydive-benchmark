def train(seed):
    x = seed
    for _ in range(12):
        x = (x * 53 + 7) % 997
    return x, sum((x - v) ** 2 for v in [21, 34, 55])
