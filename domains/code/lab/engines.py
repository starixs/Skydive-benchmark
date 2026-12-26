"""Trusted, bounded, pure implementations. Candidate input is data only."""


def search(policy, case):
    labels, query = case
    if policy["trim"]:
        query = query.strip()
    if policy["fold_case"]:
        query = query.casefold()
    matches = []
    for i, raw in enumerate(labels):
        value = raw.casefold() if policy["fold_case"] else raw
        condition = {"exact": value == query,
                     "prefix": value.startswith(query),
                     "contains": query in value}
        if condition[policy["mode"]]:
            matches.append(i)
    return matches


def filename(policy, case):
    title, version = case
    width = policy["width"]
    digits = str(version).zfill(width)
    if policy["overflow"] == "clip" and width:
        digits = digits[-width:]
    return title + policy["separator"] + digits


def queue(policy, case):
    capacity, incoming = case
    buffer, accepted = [], []
    for value in incoming:
        if len(buffer) == capacity:
            if policy["full"] == "reject":
                accepted.append(False)
                continue
            buffer.pop(0 if policy["full"] == "oldest" else -1)
        buffer.append(value)
        accepted.append(True)
    return [buffer, accepted if policy["report"] else None]


def params(policy, case):
    if "limit" in case and "pages" in case:
        if policy["equal_ok"] and case["limit"] == case["pages"]:
            return case["pages"]
        if policy["both"] == "error":
            return "CONFLICT"
        return case[policy["both"]]
    return case.get("pages", case.get("limit", policy["fallback"]))


def page(policy, case):
    # This fake server has exactly two pages. The log is the attempted request.
    wire = case - policy["base"] + 1
    if policy["validate"] and not 1 <= wire <= 2:
        return ["RANGE", []]
    return [{1: ["A", "B"], 2: ["C", "D"]}.get(wire, "SERVER_RANGE"), [wire]]


def orders(policy, case):
    rows, passes = case
    table = []
    for _ in range(passes):
        candidates = sorted(rows, key=lambda x: x[1], reverse=policy["keep"] == "latest")
        seen = set()
        for row in candidates:
            key = row[0] if policy["key"] == "order" else tuple(row[:2])
            if key in seen:
                continue
            seen.add(key)
            if policy["write"] == "upsert":
                table = [old for old in table if old[0] != row[0]]
            table.append(row)
    return sorted(table)


def classifier(policy, case):
    truth, scores = case
    labels = [int(score >= policy["threshold"]) for score in scores]
    table = None
    if policy["matrix"]:
        table = {"positive": [0, 0], "negative": [0, 0]}
        for actual, predicted in zip(truth, labels):
            table["positive" if actual else "negative"][1 - predicted] += 1
    return [labels, table]


def rolling(policy, case):
    numbers, width = case
    if len(numbers) < width:
        return [] if policy["short"] == "empty" else "SHORT"
    op = {"sum": sum, "max": max, "min": min}[policy["operation"]]
    return [op(numbers[i:i+width]) for i in range(0, len(numbers)-width+1, policy["stride"])]


def shipping(total, variant):
    threshold = {"fixed": 100, "over_only": 101, "early": 99}[variant]
    return 0 if total >= threshold else 8
