import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("create table if not exists users (id integer primary key, name text, email text, role text)")
    return con


def add_user(con, name, email, role="user"):
    con.execute("insert into users (name, email, role) values (?, ?, ?)", (name, email, role))
    con.commit()


def find_user(con, name):
    """Users whose name is exactly `name`."""
    rows = con.execute("select id, name, email, role from users where name = ?", (name,)).fetchall()
    return [dict(zip(("id", "name", "email", "role"), r)) for r in rows]
