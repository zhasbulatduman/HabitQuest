# Database connection and session dependency.
from collections.abc import Generator
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session, create_engine

# A new file name: the old habitquest.db has no users, so its table does not fit.
DATABASE_URL = "sqlite:///" + str(Path(__file__).resolve().parent / "habitquest_v2.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
