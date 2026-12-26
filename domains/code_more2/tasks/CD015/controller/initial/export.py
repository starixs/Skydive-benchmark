from sinks import writer as receive

def export(rows):
    return receive(rows, enabled_only=True, skipped=False)
