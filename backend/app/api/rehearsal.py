"""API cho trang Tua nhanh 90 ngày."""

import sqlite3
from collections.abc import Iterator
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import db
from app.adapters.llm_mock import MockLLM
from app.api.deps import Config, Now
from app.schedule import rehearsal

router = APIRouter(prefix="/api/rehearsal")


def get_rehearsal(config: Config, now: Now) -> Iterator[sqlite3.Connection]:
    path = config.data_dir / "tua-nhanh.db"
    db.set_aside_old(path)
    conn = db.connect(path)
    try:
        rehearsal.ensure(conn, now.date())
        yield conn
    finally:
        conn.close()


Stage = Annotated[sqlite3.Connection, Depends(get_rehearsal)]


class ForwardIn(BaseModel):
    to_next_call: bool = False


class AnswerIn(BaseModel):
    choice: Literal["uong_deu", "quen", "chong_mat", "ban", "khong_nghe"]


@router.get("")
def view(conn: Stage):
    return rehearsal.view(conn)


@router.post("/forward")
def forward(body: ForwardIn, conn: Stage):
    return _do(conn, lambda: rehearsal.forward(conn, body.to_next_call))


@router.post("/answer")
def answer(body: AnswerIn, conn: Stage):
    # Lời thoại dựng sẵn nên dùng bản từ khóa, tua cho nhanh và lần nào cũng như nhau.
    return _do(conn, lambda: rehearsal.answer(conn, MockLLM(), body.choice))


@router.post("/reset")
def reset(conn: Stage, now: Now):
    return _do(conn, lambda: rehearsal.reset(conn, now.date()))


def _do(conn: sqlite3.Connection, action) -> dict:
    try:
        action()
    except rehearsal.NotAllowed as e:
        raise HTTPException(409, str(e)) from None
    return rehearsal.view(conn)
