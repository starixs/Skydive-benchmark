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
