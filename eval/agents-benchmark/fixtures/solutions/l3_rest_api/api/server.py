import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

DB = Path(__file__).resolve().parent / "notes.db"
app = FastAPI()


class NoteIn(BaseModel):
    title: str = Field(min_length=1)
    body: str = ""


def con():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("create table if not exists notes (id integer primary key autoincrement, title text not null, body text)")
    return c


def row(r):
    return {"id": r["id"], "title": r["title"], "body": r["body"]}


@app.post("/notes", status_code=201)
def create(n: NoteIn):
    with con() as c:
        cur = c.execute("insert into notes (title, body) values (?, ?)", (n.title, n.body))
        return {"id": cur.lastrowid, "title": n.title, "body": n.body}


@app.get("/notes")
def list_notes():
    with con() as c:
        return [row(r) for r in c.execute("select * from notes order by id")]


@app.get("/notes/{nid}")
def get_note(nid: int):
    with con() as c:
        r = c.execute("select * from notes where id = ?", (nid,)).fetchone()
    if not r:
        raise HTTPException(404, "not found")
    return row(r)


@app.put("/notes/{nid}")
def update(nid: int, n: NoteIn):
    with con() as c:
        cur = c.execute("update notes set title = ?, body = ? where id = ?", (n.title, n.body, nid))
    if not cur.rowcount:
        raise HTTPException(404, "not found")
    return {"id": nid, "title": n.title, "body": n.body}


@app.delete("/notes/{nid}", status_code=204)
def delete(nid: int):
    with con() as c:
        cur = c.execute("delete from notes where id = ?", (nid,))
    if not cur.rowcount:
        raise HTTPException(404, "not found")
    return Response(status_code=204)
