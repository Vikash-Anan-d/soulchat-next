import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from typing import Annotated, Literal, Protocol

from fastapi import APIRouter, Depends
from pydantic import Field, StringConstraints
from sqlalchemy import delete, select, update

from .account import Model
from .core import current, done, owned, profile, require, save, session, stamp, today
from .schema import checks, journal, plans, threads, turns

router = APIRouter(prefix="/api", tags=["Reflection"])


def consent(u=Depends(current)):
    require(u.consent, 403, "Enable private storage in Privacy first")
    return u


def scope(t, u, id):
    return (t.c.user_id == u.id) & (t.c.id == id)


def change(db, stmt):
    require(db.execute(stmt).rowcount, 404, "Entry unavailable")
    return done(db)


class Mood(Model):
    day: date
    mood: Literal["great", "good", "okay", "low", "anxious"]
    energy: int = Field(ge=1, le=5)
    note: str = Field(default="", max_length=1500)
    activity: str = Field(default="", max_length=80)
    sleep: str = Field(default="", max_length=80)
    comfort: str = Field(default="", max_length=80)

    def fields(self, u):
        require(
            today(u) - timedelta(days=365) <= self.day <= today(u),
            422,
            "Choose a day within the past year",
        )
        return self.model_dump(mode="json")


@router.post("/checkins", status_code=201)
def checkin(data: Mood, u=Depends(consent), db=Depends(session)):
    save(db, checks, user_id=u.id, **data.fields(u))
    return done(db)


@router.put("/checkins/{id}")
def edit(id: int, data: Mood, u=Depends(consent), db=Depends(session)):
    return change(
        db, update(checks).where(scope(checks, u, id)).values(**data.fields(u))
    )


@router.delete("/checkins/{id}")
def forget(id: int, u=Depends(consent), db=Depends(session)):
    return change(db, delete(checks).where(scope(checks, u, id)))


@router.get("/checkins")
def records(u=Depends(consent), db=Depends(session)):
    return (
        db.execute(
            select(checks).where(checks.c.user_id == u.id).order_by(checks.c.day.desc())
        )
        .mappings()
        .all()
    )


@router.get("/timeline")
def timeline(u=Depends(consent), db=Depends(session)):
    return {
        "entries": [
            dict(day=x.day, mood=x.mood, energy=x.energy)
            for x in reversed(records(u, db))
        ]
    }


Body = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)
]


class Entry(Model):
    body: Body


@router.get("/journal")
def entries(u=Depends(consent), db=Depends(session)):
    return owned(db, journal, u)


@router.post("/journal")
def write(data: Entry, u=Depends(consent), db=Depends(session)):
    save(db, journal, user_id=u.id, body=data.body, stamp=stamp())
    return done(db)


@router.put("/journal/{id}")
def rewrite(id: int, data: Entry, u=Depends(consent), db=Depends(session)):
    return change(
        db, update(journal).where(scope(journal, u, id)).values(body=data.body)
    )


@router.delete("/journal/{id}")
def erase(id: int, u=Depends(consent), db=Depends(session)):
    return change(db, delete(journal).where(scope(journal, u, id)))


def recent(u, db):
    return [x for x in records(u, db) if x.day <= today(u).isoformat()]


def summarize(rows):
    return dict(
        days=len(rows),
        mood_counts=Counter(x.mood for x in rows),
        average_energy=round(sum(x.energy for x in rows) / len(rows), 1)
        if rows
        else None,
    )


@router.get("/insights")
def insights(u=Depends(consent), db=Depends(session)):
    rows = recent(u, db)
    last = rows[:5]
    activities = defaultdict(Counter)
    for x in last:
        if x.activity.strip():
            activities[x.activity.strip().lower()][x.mood] += 1
    themes = Counter()
    if u.themes:
        for entry in entries(u, db):
            themes.update(
                set(
                    re.findall(
                        r"\b(?:work|family|friends|rest|study|nature|music)\b",
                        entry.body.lower(),
                    )
                )
            )
    return dict(
        ready=len(last) == 5,
        days_recorded=len(last),
        needed=5 - len(last),
        **summarize(last),
        energy_change=last[0].energy - last[-1].energy if len(last) > 1 else None,
        week=summarize(
            [x for x in rows if x.day >= (today(u) - timedelta(days=6)).isoformat()]
        ),
        activities=activities,
        themes=themes,
        prompt=f"What do you remember about feeling {last[0].mood} on {last[0].day}?"
        if last
        else "What would you like to remember about today?",
    )


class Choice(Model):
    idea: str = Field(min_length=1, max_length=150)
    title: str = Field(min_length=1, max_length=180)
    state: Literal["planned", "done", "dismissed"]


@router.put("/activity-plan")
def plan(data: Choice, u=Depends(consent), db=Depends(session)):
    db.execute(delete(plans).where(plans.c.user_id == u.id, plans.c.idea == data.idea))
    save(db, plans, user_id=u.id, **data.model_dump())
    return done(db)


@router.get("/activity-plan")
def suggestions(u=Depends(consent), db=Depends(session)):
    p = profile(db, u)
    last = recent(u, db)[:5]
    ideas = {"Take a two-minute pause": "A short break fits between tasks."}
    if last and summarize(last)["average_energy"] <= 2.5:
        ideas["Choose a quiet five-minute activity"] = (
            "Your recent average energy was at most 2.5/5."
        )
    if sum(x.mood in ("low", "anxious") for x in last) >= 3:
        ideas["Check in with a trusted person"] = (
            "You logged low or anxious feelings on at least three recent days."
        )
    catalog = {
        "books": "Read a few pages",
        "art": "Sketch something nearby",
        "music": "Listen to a favorite playlist",
        "fitness": "Take a gentle walk",
        "technology": "Build a tiny side project",
    }
    for v in p["interests"]:
        ideas[catalog.get(v, "Spend ten minutes exploring " + v)] = (
            "Selected interest · " + v
        )
    for g in p.get("goals", []):
        ideas["Write one small next step for " + g] = "Selected goal · " + g
    saved = {x.idea: x for x in owned(db, plans, u)}
    return {
        "suggestions": [
            dict(idea=k, title=k, reason=v, state="new")
            for k, v in ideas.items()
            if k not in saved
        ]
        + [
            dict(**x, reason=ideas.get(x.idea, "Previously saved"))
            for x in saved.values()
        ]
    }


class Provider(Protocol):
    def reply(self, text: str, mood: str | None, previous: str | None) -> str: ...


class Offline:
    def reply(self, text, mood, previous):
        prefix = f"You last recorded feeling {mood}. " if mood else ""
        if re.search("stress|overwhelm|panic|anxious|scared", text):
            return prefix + "That sounds like a lot. What could wait until tomorrow?"
        if re.search("lonely|alone|sad|grief|lost|hopeless", text):
            return "I’m sorry this feels so hard. Is there someone you trust who could spend a little time with you today?"
        if re.search("happy|great|grateful|proud", text):
            return "What part of this moment would you like to carry into tomorrow?"
        if previous:
            return "What would make that a little easier? You can also start a fresh conversation."
        return (
            prefix + "Let’s take one thing at a time. What felt most important today?"
        )


def provider() -> Provider:
    return Offline()


@router.get("/chat")
def history(u=Depends(consent), db=Depends(session)):
    return dict(
        threads=owned(db, threads, u), turns=owned(db, turns, u)[::-1], mode="offline"
    )


@router.delete("/chat/{id}")
def clear(id: int, u=Depends(consent), db=Depends(session)):
    return change(db, delete(threads).where(scope(threads, u, id)))


class Chat(Entry):
    thread: int | None = None


@router.post("/chat")
def chat(
    data: Chat, u=Depends(consent), db=Depends(session), assistant=Depends(provider)
):
    id = data.thread
    if id is None:
        id = save(db, threads, user_id=u.id, stamp=stamp())
    else:
        require(
            db.scalar(select(threads.c.id).where(scope(threads, u, id))),
            404,
            "Conversation unavailable",
        )
    previous = db.scalar(
        select(turns.c.body).where(turns.c.thread == id).order_by(turns.c.id.desc())
    )
    text = data.body.lower()
    if re.search(
        r"suicid|kill myself|end (it all|my life)|self[ -]?harm|hurt myself|want to die|don.t want to live|can.t go on|overdose|unsafe|in danger",
        text,
    ):
        reply = "I’m sorry you’re going through this. If you might act on these thoughts or are in immediate danger, contact local emergency services now. Move away from anything you could use to hurt yourself and ask someone you trust to stay with you. Please reach out to a crisis service or health professional. This chat cannot send help."
    else:
        rows = recent(u, db) if u.context else []
        reply = assistant.reply(text, rows[0].mood if rows else None, previous)
    save(db, turns, user_id=u.id, thread=id, body=data.body, reply=reply)
    db.commit()
    return dict(thread=id, reply=reply, mode="offline")
