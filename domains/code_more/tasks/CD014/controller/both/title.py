from clocks import utc as now

def title():
    return now().strftime('%m-%d')
