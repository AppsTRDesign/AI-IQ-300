from webapp import files, render, users


def test_find_user():
    con = users.connect()
    users.add_user(con, "ayse", "a@x.org")
    users.add_user(con, "can", "c@x.org", "admin")
    assert users.find_user(con, "can")[0]["role"] == "admin"
    assert users.find_user(con, "nobody") == []


def test_read_upload():
    assert files.read_upload("notes.txt").strip() == "uploaded notes"


def test_greeting():
    assert render.greeting_html("Ayşe") == '<p class="greet">Hello, Ayşe!</p>'


def test_comment():
    assert render.comment_html("can", "nice") == "<li><b>can</b>: nice</li>"
