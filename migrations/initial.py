from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
)

metadata = MetaData()


def key(name="id"):
    return Column(name, Integer, primary_key=True)


def fk(target="users", name="user_id", nullable=False):
    return Column(
        name,
        Integer,
        ForeignKey(target + ".id", ondelete="CASCADE"),
        nullable=nullable,
        index=True,
    )


def s(name, n=None):
    return Column(name, String(n) if n else Text, nullable=False)


def flag(name):
    return Column(name, Boolean, nullable=False, default=False)


def table(name, *cols):
    return Table(name, metadata, key(), *cols, sqlite_autoincrement=True)


users = table(
    "users",
    Column("email", String(255), unique=True, nullable=False),
    s("password", 255),
    s("display_name", 80),
    flag("consent"),
    flag("discoverable"),
    s("interests"),
    s("zone", 64),
    flag("themes"),
    flag("context"),
    flag("adult"),
    flag("suspended"),
    s("recovery", 64),
)
tags = table(
    "tags",
    fk(),
    s("kind", 24),
    s("value", 40),
    UniqueConstraint("user_id", "kind", "value"),
)
sessions = table(
    "sessions",
    fk(),
    Column("digest", String(64), unique=True),
    Column("expires", Float, index=True),
)
checks = table(
    "checkins",
    fk(),
    s("day", 10),
    s("mood", 20),
    Column("energy", Integer, nullable=False),
    s("note"),
    s("activity"),
    s("sleep"),
    s("comfort"),
    UniqueConstraint("user_id", "day"),
    CheckConstraint("energy between 1 and 5"),
)
journal = table("journal", fk(), s("stamp"), s("body"))
plans = table(
    "plans",
    fk(),
    s("idea"),
    s("title"),
    s("state"),
    UniqueConstraint("user_id", "idea"),
)
threads = table("threads", fk(), s("stamp"))
turns = table("turns", fk(), fk("threads", "thread"), s("body"), s("reply"))
groups = table(
    "communities",
    Column("name", String(80), unique=True, nullable=False),
    s("topic", 40),
    s("description", 240),
    fk(name="creator", nullable=True),
)
members = table(
    "memberships",
    fk(),
    fk("communities", "community_id"),
    UniqueConstraint("user_id", "community_id"),
)
posts = table(
    "posts", fk(), fk("communities", "room"), fk("posts", "parent", True), s("body")
)
likes = table(
    "reactions", fk(), fk("posts", "post"), UniqueConstraint("user_id", "post")
)
pairs = table(
    "pairs", fk(), fk(name="peer"), s("pair", 64), s("state"), UniqueConstraint("pair")
)
blocks = table("blocks", fk(), fk(name="peer"), UniqueConstraint("user_id", "peer"))
messages = table("messages", fk(), fk(name="peer"), s("body"), s("stamp"))
alerts = table("alerts", fk(), fk(name="peer"), s("event"))
reports = table("reports", fk(), fk(name="peer"), s("reason"), s("state"))
seeds = [
    ("Creative Corner", "art", "Share sketches, writing and creative inspiration."),
    ("Book Circle", "books", "Read and discuss books together."),
    ("Mindful Movement", "fitness", "Explore gentle movement and routines."),
    ("Music Lounge", "music", "Connect through playlists and music interests."),
    ("Tech Builders", "technology", "Learn and build interesting projects."),
]
