from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any


class SessionCreate(BaseModel):
    title: str = Field(default="新会话", max_length=200)


class SessionUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    content: Optional[Dict[str, Any]] = None


class SessionResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    content: Dict[str, Any]

    class Config:
        from_attributes = True
