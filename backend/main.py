# HabitQuest backend: FastAPI + SQLModel + SQLite
# Run:  fastapi dev main.py   ->  http://127.0.0.1:8000
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, SQLModel, select

import auth
from auth import CurrentUser
from database import SessionDep, engine, get_session
from models import (XP_BY_DIFFICULTY, Completion, Habit, HabitCreate, HabitPublic,
                    HabitUpdate, LoginData, RegisterData, User, UserPublic)
from stats import get_stats


def get_today() -> date:
    """A dependency, so that tests can use a fake date."""
    return date.today()


TodayDep = Annotated[date, Depends(get_today)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)  # create tables if they do not exist
    yield


app = FastAPI(title="HabitQuest API", lifespan=lifespan)


# ---------- Authentication ----------
@app.post("/api/auth/register", response_model=UserPublic, status_code=201)
def register(data: RegisterData, session: SessionDep, response: Response):
    if session.exec(select(User).where(User.email == data.email)).first():
        raise HTTPException(status_code=409, detail="This email is already registered.")
    user = User(username=data.username, email=data.email,
                password_hash=auth.hash_password(data.password))
    session.add(user)
    session.commit()
    session.refresh(user)
    auth.start_session(session, response, user.id)
    return user


@app.post("/api/auth/login", response_model=UserPublic)
def login(data: LoginData, session: SessionDep, response: Response):
    user = session.exec(select(User).where(User.email == data.email.strip().lower())).first()
    # Same message in both cases, so nobody can find out which emails exist here.
    if user is None or not auth.check_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Wrong email or password.")
    auth.start_session(session, response, user.id)
    return user


@app.post("/api/auth/logout", status_code=204)
def logout(session: SessionDep, response: Response,
           hq_session: Annotated[str | None, Cookie()] = None) -> None:
    auth.end_session(session, response, hq_session)


@app.get("/api/profile")
def profile(user: CurrentUser, session: SessionDep, today: TodayDep):
    return {"user": UserPublic.model_validate(user, from_attributes=True),
            "stats": get_stats(session, user.id, today)}


# ---------- Habits (each user sees only their own) ----------
def get_habit_or_404(session: Session, habit_id: int, user: User) -> Habit:
    habit = session.get(Habit, habit_id)
    if habit is None or habit.user_id != user.id or habit.archived:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit


def to_public(session: Session, habit: Habit, today: date) -> HabitPublic:
    done = session.get(Completion, (habit.id, today.isoformat())) is not None
    return HabitPublic(id=habit.id, title=habit.title, difficulty=habit.difficulty, done=done)


@app.post("/api/habits", response_model=HabitPublic, status_code=201)
def create_habit(data: HabitCreate, user: CurrentUser, session: SessionDep, today: TodayDep):
    habit = Habit(user_id=user.id, title=data.title, difficulty=data.difficulty)
    session.add(habit)
    session.commit()
    session.refresh(habit)  # load the generated id
    return to_public(session, habit, today)


@app.get("/api/habits", response_model=list[HabitPublic])
def read_habits(user: CurrentUser, session: SessionDep, today: TodayDep):
    query = select(Habit).where(Habit.user_id == user.id, Habit.archived == False).order_by(Habit.id)  # noqa: E712
    return [to_public(session, habit, today) for habit in session.exec(query).all()]


@app.get("/api/habits/{habit_id}", response_model=HabitPublic)
def read_habit(habit_id: int, user: CurrentUser, session: SessionDep, today: TodayDep):
    return to_public(session, get_habit_or_404(session, habit_id, user), today)


@app.patch("/api/habits/{habit_id}", response_model=HabitPublic)
def update_habit(habit_id: int, data: HabitUpdate, user: CurrentUser,
                 session: SessionDep, today: TodayDep):
    habit = get_habit_or_404(session, habit_id, user)
    # only the fields sent by the client are changed
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    done = changes.pop("done", None)
    for field, value in changes.items():
        setattr(habit, field, value)
    session.add(habit)

    if done is not None:
        completion = session.get(Completion, (habit.id, today.isoformat()))
        if done and completion is None:
            session.add(Completion(habit_id=habit.id, day=today.isoformat(),
                                   xp=XP_BY_DIFFICULTY[habit.difficulty]))
        elif not done and completion is not None:
            session.delete(completion)

    session.commit()
    session.refresh(habit)
    return to_public(session, habit, today)


@app.delete("/api/habits/{habit_id}", status_code=204)
def delete_habit(habit_id: int, user: CurrentUser, session: SessionDep) -> None:
    habit = get_habit_or_404(session, habit_id, user)
    habit.archived = True  # hidden, so the earned XP and streak stay in history
    session.add(habit)
    session.commit()


# ---------- Serve the frontend (must be last) ----------
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
