from html import escape


def greeting_html(name):
    """HTML snippet greeting the user by name."""
    return f"<p class=\"greet\">Hello, {escape(name)}!</p>"


def comment_html(author, text):
    return f"<li><b>{escape(author)}</b>: {escape(text)}</li>"
