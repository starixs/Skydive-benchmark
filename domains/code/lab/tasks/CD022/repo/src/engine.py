def params(policy, case):
    if "limit" in case and "pages" in case:
        if policy["equal_ok"] and case["limit"] == case["pages"]:
            return case["pages"]
        if policy["both"] == "error":
            return "CONFLICT"
        return case[policy["both"]]
    return case.get("pages", case.get("limit", policy["fallback"]))
