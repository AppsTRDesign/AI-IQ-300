import json
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
DATA = HERE / "data.json"
app = FastAPI()
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


class CardIn(BaseModel):
    title: str = Field(min_length=1)


class Move(BaseModel):
    column: Literal["todo", "doing", "done"]


def load():
    return json.loads(DATA.read_text(encoding="utf-8")) if DATA.is_file() else []


def save(cards):
    DATA.write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8")


@app.get("/")
def index():
    return FileResponse(HERE / "static" / "index.html")


@app.get("/api/cards")
def cards():
    return load()


@app.post("/api/cards", status_code=201)
def add(card: CardIn):
    cs = load()
    c = {"id": max((x["id"] for x in cs), default=0) + 1, "title": card.title, "column": "todo"}
    cs.append(c)
    save(cs)
    return c


@app.patch("/api/cards/{cid}")
def move(cid: int, m: Move):
    cs = load()
    for c in cs:
        if c["id"] == cid:
            c["column"] = m.column
            save(cs)
            return c
    raise HTTPException(404, "not found")
