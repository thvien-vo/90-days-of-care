"""Thứ dùng chung cho các API: kết nối cơ sở dữ liệu, dịch vụ AI, giờ hiện tại."""

import sqlite3
from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

from fastapi import Depends, Request

from app import db
from app.adapters.factory import Adapters
from app.config import Settings


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_adapters(request: Request) -> Adapters:
    return request.app.state.adapters


def get_conn(settings: Annotated[Settings, Depends(get_settings_dep)]) -> Iterator[sqlite3.Connection]:
    conn = db.connect(settings.db_path)
    try:
        yield conn
    finally:
        conn.close()


def get_now() -> datetime:
    return datetime.now()


Conn = Annotated[sqlite3.Connection, Depends(get_conn)]
Services = Annotated[Adapters, Depends(get_adapters)]
Config = Annotated[Settings, Depends(get_settings_dep)]
Now = Annotated[datetime, Depends(get_now)]
