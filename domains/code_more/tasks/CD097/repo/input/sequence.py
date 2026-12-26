def f(a,last=False):
    indexes={}
    for i,x in enumerate(a):
        if last or x not in indexes: indexes[x]=i
    return [a[i] for i in sorted(indexes.values())]
