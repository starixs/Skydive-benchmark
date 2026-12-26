from sinks import memory as receive

def export(rows):
    return receive(rows, enabled_only=True, skipped=False)
