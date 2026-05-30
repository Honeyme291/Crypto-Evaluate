from fastapi import APIRouter, HTTPException
from services.session_manager import SessionManager
from schemas.session import SessionCreate, SessionResponse
from typing import List

router = APIRouter()


@router.get("/", response_model=List[SessionResponse])
async def list_sessions():
    return await SessionManager.list_sessions()


@router.post("/", response_model=SessionResponse, status_code=201)
async def create_session(body: SessionCreate):
    return await SessionManager.create_session(title=body.title)


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    session = await SessionManager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/{session_id}", status_code=204)
async def delete_session(session_id: str):
    await SessionManager.delete_session(session_id)
