import os, uuid
from dotenv import load_dotenv
from sqlalchemy import *

load_dotenv()
engine = create_engine(
    os.getenv("TEST_DB")
    or "postgresql+psycopg://postgres:"
    + os.getenv("DB_PASSWORD", "")
    + "@127.0.0.1:55432/postgres",
    pool_pre_ping=True,
)
meta = MetaData()
users = Table(
    "users",
    meta,
    Column("email", String, primary_key=True),
    Column("secret", String),
    Column("company", String, unique=True),
)
sessions = Table(
    "sessions",
    meta,
    Column("token", String, primary_key=True),
    Column("company", String),
    Column("expires", Float),
)
objects = Table(
    "objects",
    meta,
    Column("id", String, primary_key=True),
    Column("company", String, index=True),
    Column("kind", String, index=True),
    Column("body", JSON),
    Column("created", Float),
)


def uid():
    return uuid.uuid4().hex
