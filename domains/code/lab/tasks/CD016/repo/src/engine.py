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
