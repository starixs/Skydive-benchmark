def shipping(total, variant):
    threshold = {"fixed": 100, "over_only": 101, "early": 99}[variant]
    return 0 if total >= threshold else 8
