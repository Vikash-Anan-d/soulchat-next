"""Operator-only report queue. Requires direct database access."""

import argparse

from sqlalchemy import delete, select, update

from .core import SessionLocal
from .schema import reports, sessions, users


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["list", "dismiss", "suspend"])
    parser.add_argument("id", nargs="?", type=int)
    args = parser.parse_args()
    with SessionLocal.begin() as db:
        query = select(reports).where(reports.c.state == "open")
        if args.action == "list":
            for row in db.execute(query):
                print(repr(row))
            return
        r = db.execute(query.where(reports.c.id == args.id).with_for_update()).first()
        if not r:
            parser.error("Open report ID required")
        if args.action == "suspend":
            db.execute(
                update(users)
                .where(users.c.id == r.peer)
                .values(suspended=True, discoverable=False)
            )
            db.execute(delete(sessions).where(sessions.c.user_id == r.peer))
        db.execute(
            update(reports).where(reports.c.id == r.id).values(state=args.action)
        )


if __name__ == "__main__":
    main()
