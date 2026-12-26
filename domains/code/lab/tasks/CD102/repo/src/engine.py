def rolling(policy, case):
    numbers, width = case
    if len(numbers) < width:
        return [] if policy["short"] == "empty" else "SHORT"
    op = {"sum": sum, "max": max, "min": min}[policy["operation"]]
    return [op(numbers[i:i+width]) for i in range(0, len(numbers)-width+1, policy["stride"])]
