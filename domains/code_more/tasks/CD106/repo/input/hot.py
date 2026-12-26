def import_rows(rows,reader):
    return [reader(r['file']) for r in rows]

def list_orders(rows,lookup):
    return [lookup(r['customer']) for r in rows]
