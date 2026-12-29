import os
import uuid

if os.getenv("APP_ENV") == "production":
    raise RuntimeError("Production requires apps.engine.database")
from contextvars import ContextVar
from pathlib import Path

from sqlalchemy import JSON, String, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.pool import NullPool

ROOT = Path(os.getenv("CM_DATA", ".data")).resolve()
request_root = ContextVar("request_root", default=ROOT)
ROOT.mkdir(parents=True, exist_ok=True)
URL = (
    os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///{ROOT}/bids.sqlite")
    .replace("postgresql://", "postgresql+asyncpg://")
    .replace("sslmode=", "ssl=")
)
engine = create_async_engine(URL, poolclass=NullPool)
request_engine = ContextVar("request_engine", default=engine)
sessions = async_sessionmaker(engine, expire_on_commit=False)


def session():
    return sessions(bind=request_engine.get())


class Base(DeclarativeBase):
    pass


class Record(Base):
    __tablename__ = "cm_records"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)
    org: Mapped[str] = mapped_column(String(80), index=True)
    data: Mapped[dict] = mapped_column(JSON)
    revision: Mapped[int] = mapped_column(default=1)
    __mapper_args__ = {"version_id_col": revision}


def uid():
    return uuid.uuid4().hex


def record(kind, org, data, id=None):
    return Record(id=id or uid(), kind=kind, org=org, data=data)


def s3():
    import boto3

    return boto3.client(
        "s3",
        endpoint_url=os.getenv("S3_ENDPOINT"),
        region_name=os.getenv("AWS_DEFAULT_REGION", "auto"),
    )


BUCKET = os.getenv("S3_BUCKET")


def put(content):
    key = uid()
    if BUCKET:
        s3().put_object(Bucket=BUCKET, Key="private/" + key, Body=content)
    else:
        f = request_root.get() / key
        f.write_bytes(content)
        f.chmod(0o600)
    return key


def get(key):
    if not isinstance(key, str) or len(key) != 32 or not key.isalnum():
        raise ValueError("Invalid file ID")
    if BUCKET:
        return s3().get_object(Bucket=BUCKET, Key="private/" + key)["Body"].read()
    return (request_root.get() / key).read_bytes()


async def items(db, kind, org=None):
    stmt = select(Record).where(Record.kind == kind)
    if org:
        stmt = stmt.where(Record.org == org)
    return list((await db.scalars(stmt)).all())
