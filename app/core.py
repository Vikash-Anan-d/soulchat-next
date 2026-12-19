import hashlib
import os
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException, Request
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from .schema import sessions, tags, users

prod = os.getenv("APP_ENV") == "production"
social = os.getenv("SOCIAL_ENABLED") == "1"
url = os.getenv("DATABASE_URL", "sqlite:///./soulchat.db")
if prod and (
    not url.startswith("postgresql+psycopg://")
    or not os.getenv("ORIGIN", "").startswith("https://")
):
    raise RuntimeError("Configure PostgreSQL and HTTPS ORIGIN")
engine = create_engine(
    url,
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def pragma(conn, _):
        conn.execute("pragma foreign_keys=ON")


SessionLocal = sessionmaker(engine)


def session():
    with SessionLocal() as db:
        yield db


def require(condition, code=403, message="Permission required"):
    if not condition:
        raise HTTPException(code, message)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def now():
    return datetime.now(timezone.utc)


def today(u):
    return now().astimezone(ZoneInfo(u.zone)).date()


def stamp():
    return now().isoformat(timespec="minutes")


cookie = "__Host-soul" if prod else "soul"


def current(request: Request, db=Depends(session)):
    if engine.dialect.name == "sqlite" and request.method != "GET":
        db.connection().exec_driver_sql("BEGIN IMMEDIATE")
    token = request.cookies.get(cookie, "")
    u = db.execute(
        select(users)
        .join(sessions)
        .where(
            sessions.c.digest == digest(token),
            sessions.c.expires > time.time(),
            ~users.c.suspended,
        )
        .with_for_update()
    ).first()
    require(u, 401, "Please sign in again")
    return u


def owned(db, t, u):
    return (
        db.execute(select(t).where(t.c.user_id == u.id).order_by(t.c.id.desc()))
        .mappings()
        .all()
    )


def profile(db, u):
    d = {
        k: u._mapping[k]
        for k in (
            "id",
            "display_name",
            "email",
            "consent",
            "discoverable",
            "themes",
            "context",
            "zone",
        )
    }
    for row in owned(db, tags, u):
        d.setdefault(row.kind, []).append(row.value)
    d.setdefault("interests", [])
    return dict(d, today=today(u), social=social)


def save(db, t, **data):
    return db.execute(t.insert().values(**data)).inserted_primary_key[0]


def done(db):
    db.commit()
    return {"saved": True}
