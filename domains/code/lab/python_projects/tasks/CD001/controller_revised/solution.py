from decimal import Decimal, ROUND_HALF_UP

def legacy(price, factor):
    return str(float(price) * float(factor))

def amount(price, factor):
    value = Decimal(price) * Decimal(factor)
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

export = amount
preview = legacy
