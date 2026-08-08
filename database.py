from typing import Annotated
from fastapi import Depends
from sqlmodel import Session, SQLModel, create_engine
from settings import Settings

settings = Settings()

DATABASE_URL = settings.database_url

engine = create_engine(DATABASE_URL, echo=True)


# create_db_and_tables(): This function looks at every class that has table=True (same as Hero model) and executes the raw SQL commands to create those tables in your .db file.
def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


# SessionDep (Dependency Injection): This is FastAPI magic. Every time a user makes an API request to your app, SessionDep opens a new, temporary connection (a Session) to the database, and safely closes it when the request is done.
SessionDep = Annotated[Session, Depends(get_session)]
