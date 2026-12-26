def filename(policy, case):
    title, version = case
    width = policy["width"]
    digits = str(version).zfill(width)
    if policy["overflow"] == "clip" and width:
        digits = digits[-width:]
    return title + policy["separator"] + digits
