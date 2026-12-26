from decimal import Decimal, ROUND_HALF_UP

def legacy(price, factor):
    return str(float(price) * float(factor))

preview = legacy
export = legacy
