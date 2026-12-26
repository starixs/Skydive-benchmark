from clocks import beijing as now

def title():
    return now().strftime('%m-%d')
