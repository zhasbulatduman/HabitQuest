# Database tables and request / response schemas.
import re

from pydantic import field_validator
from sqlmodel import Field, SQLModel

XP_BY_DIFFICULTY = {"easy": 10, "medium": 20, "hard": 30}
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def check_difficulty(value):
    """Shared rule: difficulty must be easy, medium or hard."""
    if value is not None and value not in XP_BY_DIFFICULTY:
        raise ValueError("difficulty must be easy, medium or hard")
    return value


def clean_email(value):
    value = value.strip().lower()
    if not EMAIL_PATTERN.match(value):
        raise ValueError("Enter a valid email address.")
    return value


# ---------- Tables ----------
class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str
    email: str = Field(unique=True, index=True)
    password_hash: str


class UserSession(SQLModel, table=True):
    token_hash: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    expires_at: float


class Habit(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    title: str
    difficulty: str
    archived: bool = False


class Completion(SQLModel, table=True):
    """One row per habit per day. XP is stored so that history never changes."""
    habit_id: int = Field(foreign_key="habit.id", primary_key=True)
    day: str = Field(primary_key=True)  # YYYY-MM-DD
    xp: int


# ---------- Schemas ----------
class HabitCreate(SQLModel):
    model_config = {"str_strip_whitespace": True}
    title: str = Field(min_length=2, max_length=60)
    difficulty: str = "easy"

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, value):
        return check_difficulty(value)


class HabitUpdate(SQLModel):
    """Input for PATCH: every field is optional."""
    model_config = {"str_strip_whitespace": True}
    title: str | None = Field(default=None, min_length=2, max_length=60)
    difficulty: str | None = None
    done: bool | None = None  # done today

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, value):
        return check_difficulty(value)


class HabitPublic(SQLModel):
    id: int
    title: str
    difficulty: str
    done: bool


class RegisterData(SQLModel):
    username: str = Field(min_length=3, max_length=30)
    email: str = Field(max_length=100)
    password: str = Field(min_length=8, max_length=100)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value):
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Username must be at least 3 characters.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        return clean_email(value)


class LoginData(SQLModel):
    email: str = Field(max_length=100)
    password: str = Field(max_length=100)


class UserPublic(SQLModel):
    """Never contains the password hash."""
    id: int
    username: str
    email: str
