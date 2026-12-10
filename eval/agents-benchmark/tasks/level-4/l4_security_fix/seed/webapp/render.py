def greeting_html(name):
    """HTML snippet greeting the user by name."""
    return f"<p class=\"greet\">Hello, {name}!</p>"


def comment_html(author, text):
    return f"<li><b>{author}</b>: {text}</li>"
