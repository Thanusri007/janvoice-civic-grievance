"""Pydantic request, response, and error schemas for JanVoice."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    error_code: str
    message: str
    recoverable: bool = True
    action: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    database_ready: bool


class ModelStatus(BaseModel):
    model_name: str
    model_dir: str
    installed: bool
    loaded: bool
    loading: bool
    device: str
    compute_type: str
    error: Optional[str] = None


class SystemStatusResponse(BaseModel):
    backend_ready: bool
    database_ready: bool
    speech_model: ModelStatus
    supported_languages: Dict[str, Dict[str, str]]
    categories: List[str]
    demo_notice: str


class TranscriptionResponse(BaseModel):
    transcript: str
    language: str
    language_probability: float
    duration_seconds: float
    low_confidence: bool = False


class GrievanceDraft(BaseModel):
    complaint: Optional[str] = None
    category: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    village: Optional[str] = None
    citizen_name: Optional[str] = None
    department: Optional[str] = None
    contact_number: Optional[str] = None


class AgentTurnRequest(BaseModel):
    session_id: Optional[str] = None
    language: str = Field(default="en", description="Whisper language code: te, en, hi, ta, ml")
    user_input: Optional[str] = None
    action: str = Field(
        default="message",
        description="One of: start, message, update_field, confirm",
    )
    field_name: Optional[str] = None
    field_value: Optional[str] = None


class AgentTurnResponse(BaseModel):
    session_id: str
    language: str
    state: str
    agent_message: str
    draft: GrievanceDraft
    missing_fields: List[str]
    suggested_categories: List[str] = []
    ready_for_confirmation: bool = False
    reference_id: Optional[str] = None
    saved_grievance: Optional[Dict[str, Any]] = None


class GrievanceRecord(BaseModel):
    reference_id: str
    session_id: str
    language: str
    complaint: str
    category: str
    state: str
    district: str
    village: str
    citizen_name: Optional[str] = None
    department: Optional[str] = None
    contact_number: Optional[str] = None
    status: str
    created_at: str
    demo_disclaimer: str = (
        "Demonstration record only. Stored locally in JanVoice SQLite database; "
        "not submitted to any government portal."
    )
