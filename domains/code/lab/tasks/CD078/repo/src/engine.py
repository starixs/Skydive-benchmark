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
