def page(policy, case):
    # This fake server has exactly two pages. The log is the attempted request.
    wire = case - policy["base"] + 1
    if policy["validate"] and not 1 <= wire <= 2:
        return ["RANGE", []]
    return [{1: ["A", "B"], 2: ["C", "D"]}.get(wire, "SERVER_RANGE"), [wire]]
