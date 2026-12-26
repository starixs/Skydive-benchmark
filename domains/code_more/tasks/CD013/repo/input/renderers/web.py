import html
def render(value):
    return "<h1>" + html.escape(value) + "</h1>"
