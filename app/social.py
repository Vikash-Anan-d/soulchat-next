from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import delete, or_, select, update

from .account import Model, Name
from .core import current, done, owned, require, save, session, social, stamp
from .reflection import Entry
from .schema import (
    alerts,
    blocks,
    groups,
    likes,
    members,
    messages,
    pairs,
    posts,
    reports,
    tags,
    users,
)

router = APIRouter(prefix="/api", tags=["Community"])


def enabled(u=Depends(current)):
    require(social, 403, "Social features are paused")
    return u


def pair(a, b):
    return f"{min(a, b)}-{max(a, b)}"


def between(t, a, b):
    return or_(
        (t.c.user_id == a) & (t.c.peer == b), (t.c.user_id == b) & (t.c.peer == a)
    )


def hidden(db, u):
    return set(db.scalars(select(users.c.id).where(users.c.suspended))) | {
        r.peer if r.user_id == u.id else r.user_id
        for r in db.execute(
            select(blocks).where(or_(blocks.c.user_id == u.id, blocks.c.peer == u.id))
        )
    }


def peer_user(db, u, id):
    person = db.execute(
        select(users.c.id, users.c.display_name, users.c.discoverable).where(
            users.c.id == id
        )
    ).first()
    require(
        person and id != u.id and id not in hidden(db, u), 404, "Person unavailable"
    )
    return person


def relation(db, u, id):
    return db.execute(select(pairs).where(pairs.c.pair == pair(u.id, id))).first()


def friends(db, u, id):
    person = peer_user(db, u, id)
    row = relation(db, u, id)
    require(row and row.state == "accepted", 403, "Connect first")
    return person


def notify(db, u, id, event):
    save(db, alerts, user_id=id, peer=u.id, event=event)


@router.get("/people")
def people(u=Depends(enabled), db=Depends(session)):
    matches = []
    mine = {(x.kind, x.value) for x in owned(db, tags, u)}
    skip = hidden(db, u)
    for x in db.execute(
        select(users.c.id, users.c.display_name, users.c.discoverable).where(
            users.c.id != u.id
        )
    ):
        if x.id in skip:
            continue
        r = relation(db, u, x.id)
        if r and r.state == "declined":
            continue
        shared = (
            sorted(
                f"{t.kind} · {t.value}"
                for t in owned(db, tags, x)
                if (t.kind, t.value) in mine
            )
            if x.discoverable and u.discoverable
            else []
        )
        if not r and not shared:
            continue
        status = (
            "discover"
            if not r
            else "incoming"
            if r.state == "pending" and r.peer == u.id
            else r.state
        )
        matches.append(dict(id=x.id, name=x.display_name, shared=shared, status=status))
    return sorted(matches, key=lambda m: -len(m["shared"]))


@router.post("/people/{id}/{action}")
def act(
    id: int,
    action: Literal["request", "accept", "decline", "block"],
    u=Depends(enabled),
    db=Depends(session),
):
    x = peer_user(db, u, id)
    r = relation(db, u, id)
    if action == "block":
        save(db, blocks, user_id=u.id, peer=id)
        db.execute(delete(pairs).where(pairs.c.pair == pair(u.id, id)))
        db.execute(delete(alerts).where(between(alerts, u.id, id)))
    elif action == "request":
        require(
            not r
            and u.discoverable
            and x.discoverable
            and any(p["id"] == id for p in people(u, db))
        )
        save(db, pairs, user_id=u.id, peer=id, pair=pair(u.id, id), state="pending")
        notify(db, u, id, "New request")
    else:
        require(r and r.peer == u.id and r.state == "pending")
        db.execute(
            update(pairs)
            .where(pairs.c.id == r.id)
            .values(state="accepted" if action == "accept" else "declined")
        )
        if action == "accept":
            notify(db, u, id, "Request accepted")
    return done(db)


@router.post("/report/{id}")
def report(id: int, data: Entry, u=Depends(enabled), db=Depends(session)):
    require(
        id != u.id and db.scalar(select(users.c.id).where(users.c.id == id)),
        404,
        "Person unavailable",
    )
    save(db, reports, user_id=u.id, peer=id, reason=data.body, state="open")
    return done(db)


@router.get("/notifications")
def notifications(u=Depends(enabled), db=Depends(session)):
    skip = hidden(db, u)
    return [x for x in owned(db, alerts, u) if x.peer not in skip][:50]


@router.get("/messages/{id}")
def inbox(id: int, u=Depends(enabled), db=Depends(session)):
    x = friends(db, u, id)
    rows = (
        db.execute(
            select(messages)
            .where(between(messages, u.id, id))
            .order_by(messages.c.id.desc())
            .limit(100)
        )
        .mappings()
        .all()
    )
    return dict(name=x.display_name, messages=rows[::-1])


@router.post("/messages/{id}")
def send(id: int, data: Entry, u=Depends(enabled), db=Depends(session)):
    friends(db, u, id)
    save(db, messages, user_id=u.id, peer=id, body=data.body, stamp=stamp())
    notify(db, u, id, "New message")
    return done(db)


@router.get("/communities")
def communities(u=Depends(current), db=Depends(session)):
    skip = hidden(db, u)
    interests = {
        x.value for x in owned(db, tags, u) if x.kind in ("interests", "communities")
    }
    joined = {x.community_id for x in owned(db, members, u)}
    return sorted(
        [
            dict(**x, joined=x.id in joined, recommended=x.topic in interests)
            for x in db.execute(select(groups)).mappings()
            if x.creator is None or (social and x.creator not in skip)
        ],
        key=lambda x: not x["recommended"],
    )


class Group(Model):
    name: Name
    topic: str = Field(min_length=1, max_length=40)
    description: str = Field(min_length=1, max_length=240)


@router.post("/communities")
def create(data: Group, u=Depends(enabled), db=Depends(session)):
    require(data.topic.strip() and data.description.strip(), 422, "Complete all fields")
    id = save(
        db,
        groups,
        name=data.name,
        topic=data.topic.strip().lower(),
        description=data.description,
        creator=u.id,
    )
    save(db, members, user_id=u.id, community_id=id)
    return done(db)


def group(db, u, id, joined=True):
    x = next((x for x in communities(u, db) if x["id"] == id), None)
    require(x and (not joined or x["joined"]), 403, "Membership required")
    return x


@router.post("/communities/{id}/{action}")
def join(
    id: int, action: Literal["join", "leave"], u=Depends(enabled), db=Depends(session)
):
    x = group(db, u, id, False)
    if action == "join" and not x["joined"]:
        save(db, members, user_id=u.id, community_id=id)
    if action == "leave":
        db.execute(
            delete(members).where(
                members.c.user_id == u.id, members.c.community_id == id
            )
        )
    return done(db)


@router.get("/communities/{id}")
def discussion(id: int, u=Depends(enabled), db=Depends(session)):
    x = group(db, u, id)
    skip = hidden(db, u)
    visible = {}
    for p in db.execute(
        select(posts, users.c.display_name)
        .join(users)
        .where(posts.c.room == id)
        .order_by(posts.c.id)
    ).mappings():
        if p.user_id in skip or (p.parent and p.parent not in visible):
            continue
        voters = (
            set(db.scalars(select(likes.c.user_id).where(likes.c.post == p.id))) - skip
        )
        visible[p.id] = dict(**p, count=len(voters), liked=u.id in voters)
    return dict(**x, posts=list(visible.values()))


class Post(Entry):
    parent: int | None = None


@router.post("/posts/{room}")
def publish(room: int, data: Post, u=Depends(enabled), db=Depends(session)):
    group(db, u, room)
    if data.parent is not None:
        require(
            any(
                p["id"] == data.parent and not p["parent"]
                for p in discussion(room, u, db)["posts"]
            )
        )
    save(db, posts, user_id=u.id, room=room, **data.model_dump())
    return done(db)


@router.post("/react/{id}")
def react(id: int, u=Depends(enabled), db=Depends(session)):
    room = db.scalar(select(posts.c.room).where(posts.c.id == id))
    require(room and any(p["id"] == id for p in discussion(room, u, db)["posts"]))
    if not db.execute(
        delete(likes).where(likes.c.post == id, likes.c.user_id == u.id)
    ).rowcount:
        save(db, likes, user_id=u.id, post=id)
    return done(db)
