def classifier(policy, case):
    truth, scores = case
    labels = [int(score >= policy["threshold"]) for score in scores]
    table = None
    if policy["matrix"]:
        table = {"positive": [0, 0], "negative": [0, 0]}
        for actual, predicted in zip(truth, labels):
            table["positive" if actual else "negative"][1 - predicted] += 1
    return [labels, table]
