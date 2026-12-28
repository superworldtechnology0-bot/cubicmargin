"""Tenant identity is installed at the beginning of every transaction, including after commits."""

import os
from contextlib import asynccontextmanager

from sqlalchemy import event, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm import Session

from .config import postgres, validate
from .models import Event, Organization

MODE = validate()
engine = postgres(os.environ["DATABASE_URL"])


class TenantSession(Session):
    pass


@event.listens_for(TenantSession, "after_begin")
def bind_tenant(s, transaction, connection):
    if org := s.info.get("tenant"):
        connection.execute(
            text("select set_config('cm.organization', :org, true)"), dict(org=str(org))
        )


factory = async_sessionmaker(
    engine, expire_on_commit=False, sync_session_class=TenantSession
)


@asynccontextmanager
async def session(org=None):
    async with factory(info={"tenant": org}) as db:
        yield db


def query(db, model, **kw):
    org = db.info["tenant"]
    if not org:
        raise RuntimeError("Missing tenant context")
    key = model.id if model is Organization else model.organization_id
    return select(model).where(key == org).filter_by(**kw)


async def one(db, model, **kw):
    return await db.scalar(query(db, model, **kw))


async def many(db, model, **kw):
    return list((await db.scalars(query(db, model, **kw))).all())


def add(db, model, **kw):
    if not db.info.get("tenant"):
        raise RuntimeError("Missing tenant context")
    rec = model(organization_id=db.info["tenant"], **kw)
    db.add(rec)
    return rec


def audit(db, p, actor, action, **meta):
    add(
        db,
        Event,
        project_id=p.id,
        actor_user_id=actor,
        action=action,
        metadata_json=meta,
    )
