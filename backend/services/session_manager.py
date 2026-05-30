import uuid
import json
from datetime import datetime
from typing import List, Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy import Column, String, Text, DateTime, select, delete
from config import settings


class Base(DeclarativeBase):
    pass


class SessionRecord(Base):
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), nullable=False, default="新会话")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    content = Column(Text, default="{}")


engine = create_async_engine(f"sqlite+aiosqlite:///{settings.DB_PATH}", echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class SessionManager:

    @staticmethod
    async def init_db():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    @staticmethod
    async def create_session(title: str = "新会话") -> dict:
        async with AsyncSessionLocal() as db:
            record = SessionRecord(title=title)
            db.add(record)
            await db.commit()
            await db.refresh(record)
            return _record_to_dict(record)

    @staticmethod
    async def list_sessions() -> List[dict]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(SessionRecord).order_by(SessionRecord.updated_at.desc())
            )
            return [_record_to_dict(r) for r in result.scalars().all()]

    @staticmethod
    async def get_session(session_id: str) -> Optional[dict]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(SessionRecord).where(SessionRecord.id == session_id)
            )
            record = result.scalar_one_or_none()
            return _record_to_dict(record) if record else None

    @staticmethod
    async def update_session(session_id: str, content: dict, title: str = None) -> dict:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(SessionRecord).where(SessionRecord.id == session_id)
            )
            record = result.scalar_one_or_none()
            if not record:
                raise ValueError(f"Session {session_id} not found")
            record.content = json.dumps(content, ensure_ascii=False)
            record.updated_at = datetime.utcnow()
            if title:
                record.title = title
            await db.commit()
            await db.refresh(record)
            return _record_to_dict(record)

    @staticmethod
    async def delete_session(session_id: str):
        async with AsyncSessionLocal() as db:
            await db.execute(delete(SessionRecord).where(SessionRecord.id == session_id))
            await db.commit()


def _record_to_dict(record: SessionRecord) -> dict:
    return {
        "id": record.id,
        "title": record.title,
        "created_at": record.created_at.isoformat(),
        "updated_at": record.updated_at.isoformat(),
        "content": json.loads(record.content or "{}"),
    }
