from pydantic import BaseModel
from typing import Optional, Dict, Any, List


# --- New dynamic phase types ---

class ExtractedPhaseInfo(BaseModel):
    number: Optional[int] = None
    name: str
    formula_count: int = 0


class PhaseExtractionResult(BaseModel):
    title: Optional[str] = None
    phases: List[ExtractedPhaseInfo]


class PhaseTimingEvent(BaseModel):
    phase_number: Optional[int] = None
    phase_name: str
    timing: Dict[str, Any]


# --- Legacy types (backward compat) ---

class PhaseInput(BaseModel):
    setup: Optional[str] = None
    keygen: Optional[str] = None
    encrypt: Optional[str] = None
    decrypt: Optional[str] = None


class AnalysisRequest(BaseModel):
    session_id: str
    phases: PhaseInput


class TimingResult(BaseModel):
    operations: Dict[str, Any]
    total_ms: float
    last_operation_ms: float


class AnalysisResponse(BaseModel):
    session_id: str
    summary: str
    timings: Optional[TimingResult] = None
    success: bool
    error: Optional[str] = None
