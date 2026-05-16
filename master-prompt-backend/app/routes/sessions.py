from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.session import Session

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


class SessionCreate(BaseModel):
    name: str
    description: str = ""
    active_character_id: str | None = None
    settings: dict = {}


class SessionUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    active_character_id: str | None = None
    settings: dict | None = None


@router.get("")
async def list_sessions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Session).order_by(Session.updated_at.desc()))
    sessions = result.scalars().all()
    return [s.to_dict() for s in sessions]


@router.post("")
async def create_session(data: SessionCreate, db: AsyncSession = Depends(get_db)):
    session = Session(
        name=data.name,
        description=data.description,
        active_character_id=data.active_character_id,
        settings=data.settings,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session.to_dict()


@router.get("/{session_id}")
async def get_session(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.to_dict()


@router.put("/{session_id}")
async def update_session(
    session_id: str, data: SessionUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(session, field, value)

    await db.commit()
    await db.refresh(session)
    return session.to_dict()


@router.delete("/{session_id}")
async def delete_session(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    await db.delete(session)
    await db.commit()
    return {"status": "deleted", "id": session_id}
