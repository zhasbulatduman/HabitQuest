# Game logic: streaks, XP and levels.
from datetime import date, timedelta

from sqlmodel import Session, select

from models import Completion, Habit

XP_PER_LEVEL = 100


def calculate_streaks(days: set[date], today: date) -> tuple[int, int]:
    """Returns (current streak, best streak)."""
    one = timedelta(days=1)
    # The streak is still alive if today is not completed yet but yesterday was.
    day = today if today in days else today - one
    current = 0
    while day in days:
        current += 1
        day -= one

    best = run = 0
    previous = None
    for d in sorted(days):
        run = run + 1 if previous == d - one else 1
        best = max(best, run)
        previous = d
    return current, best


def get_stats(session: Session, user_id: int, today: date) -> dict:
    rows = session.exec(select(Completion).join(Habit).where(Habit.user_id == user_id)).all()
    total_xp = sum(row.xp for row in rows)
    current, best = calculate_streaks({date.fromisoformat(r.day) for r in rows}, today)
    active = session.exec(select(Habit).where(Habit.user_id == user_id, Habit.archived == False)).all()  # noqa: E712
    return {
        "totalXp": total_xp,
        "level": total_xp // XP_PER_LEVEL + 1,
        "xpInLevel": total_xp % XP_PER_LEVEL,
        "xpPerLevel": XP_PER_LEVEL,
        "streak": current,
        "bestStreak": best,
        "completed": len(rows),
        "activeHabits": len(active),
    }
