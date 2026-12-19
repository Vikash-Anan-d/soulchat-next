import secrets
import time
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints
from sqlalchemy import delete, select, update

from .core import (
    cookie,
    current,
    digest,
    done,
    owned,
    prod,
    profile,
    require,
    save,
    session,
    social,
)
from .schema import (
    alerts,
    blocks,
    checks,
    groups,
    journal,
    likes,
    members,
    messages,
    pairs,
    plans,
    posts,
    reports,
    sessions,
    tags,
    threads,
    turns,
    users,
)

router = APIRouter(prefix="/api", tags=["Account"])
ph = PasswordHasher()
dummy = ph.hash(secrets.token_urlsafe())


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]


class Login(Model):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Register(Login):
    password: str = Field(min_length=12, max_length=128)
    display_name: Name
    adult: Literal[True]


class Recovery(Login):
    password: str = Field(min_length=12, max_length=128)
    code: str = Field(min_length=32, max_length=100)


@router.post("/register", status_code=201)
def register(data: Register, db=Depends(session)):
    code = secrets.token_urlsafe(32)
    save(
        db,
        users,
        email=data.email.lower(),
        password=ph.hash(data.password),
        display_name=data.display_name,
        adult=True,
        zone="UTC",
        interests="",
        recovery=digest(code),
    )
    db.commit()
    return {"recovery": code}


@router.post("/recover")
def recover(data: Recovery, db=Depends(session)):
    code = secrets.token_urlsafe(32)
    uid = db.scalar(
        update(users)
        .where(
            users.c.email == data.email.lower(), users.c.recovery == digest(data.code)
        )
        .values(recovery=digest(code), password=ph.hash(data.password))
        .returning(users.c.id)
    )
    require(uid, 400, "Invalid recovery details")
    db.execute(delete(sessions).where(sessions.c.user_id == uid))
    db.commit()
    return {"recovery": code}


@router.post("/login")
def login(data: Login, response: Response, db=Depends(session)):
    u = db.execute(
        select(users).where(users.c.email == data.email.lower()).with_for_update()
    ).first()
    try:
        ph.verify(u.password if u else dummy, data.password)
    except VerificationError:
        require(False, 401, "Invalid credentials")
    require(u and u.adult and not u.suspended, 403, "Account unavailable")
    token = secrets.token_urlsafe(32)
    db.execute(delete(sessions).where(sessions.c.expires <= time.time()))
    save(db, sessions, user_id=u.id, digest=digest(token), expires=time.time() + 28800)
    db.commit()
    response.set_cookie(
        cookie, token, secure=prod, httponly=True, samesite="strict", max_age=28800
    )
    return {"signed_in": True}


@router.post("/logout")
def logout(response: Response, u=Depends(current), db=Depends(session)):
    db.execute(delete(sessions).where(sessions.c.user_id == u.id))
    response.delete_cookie(cookie, secure=prod, httponly=True, samesite="strict")
    return done(db)


@router.get("/me")
def me(u=Depends(current), db=Depends(session)):
    return profile(db, u)


Tag = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=1,
        max_length=40,
        pattern="^[^,]+$",
    ),
]
TagList = Annotated[list[Tag], Field(max_length=12)]


class Preferences(Model):
    consent: bool
    discoverable: bool = False
    themes: bool = False
    context: bool = False
    zone: str = Field(default="UTC", max_length=64)
    display_name: Name | None = None
    interests: TagList = []
    hobbies: TagList = []
    goals: TagList = []
    activities: TagList = []
    languages: TagList = []
    communities: TagList = []
    styles: TagList = []


@router.put("/preferences")
def preferences(data: Preferences, u=Depends(current), db=Depends(session)):
    try:
        ZoneInfo(data.zone)
    except (ZoneInfoNotFoundError, ValueError):
        require(False, 422, "Unknown time zone")
    require(not data.discoverable or social)
    db.execute(delete(tags).where(tags.c.user_id == u.id))
    for kind, values in data.model_dump().items():
        if isinstance(values, list):
            for v in sorted(set(values)):
                save(db, tags, user_id=u.id, kind=kind, value=v)
    db.execute(
        update(users)
        .where(users.c.id == u.id)
        .values(
            display_name=data.display_name or u.display_name,
            zone=data.zone,
            consent=data.consent,
            context=data.context and data.consent,
            themes=data.themes and data.consent,
            discoverable=data.discoverable,
            interests="",
        )
    )
    if not data.consent:
        for t in (checks, plans, journal, threads):
            db.execute(delete(t).where(t.c.user_id == u.id))
    elif u.context and not data.context:
        db.execute(delete(threads).where(threads.c.user_id == u.id))
    return done(db)


@router.get("/export")
def export(u=Depends(current), db=Depends(session)):
    out = {
        "profile": profile(db, u),
        "communities": db.execute(select(groups).where(groups.c.creator == u.id))
        .mappings()
        .all(),
    }
    for t in (
        checks,
        plans,
        journal,
        threads,
        turns,
        members,
        pairs,
        blocks,
        messages,
        posts,
        likes,
        reports,
        alerts,
    ):
        out[t.name] = owned(db, t, u)
    out["incoming_requests"] = (
        db.execute(select(pairs).where(pairs.c.peer == u.id)).mappings().all()
    )
    return out


@router.delete("/account")
def remove(response: Response, u=Depends(current), db=Depends(session)):
    db.execute(delete(users).where(users.c.id == u.id))
    response.delete_cookie(cookie, secure=prod, httponly=True, samesite="strict")
    db.commit()
    return {"deleted": True}
