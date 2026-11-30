"""FastAPI route definitions for JanVoice."""

import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, Response, UploadFile
from pydantic import BaseModel

from app.agent.engine import grievance_agent
from app.agent.tools import track_grievance, transcribe_audio
from app.config import CIVIC_CATEGORIES, SUPPORTED_LANGUAGES, settings
from app.database.db import check_db_health
from app.schemas.models import (
    AgentTurnRequest,
    AgentTurnResponse,
    GrievanceRecord,
    HealthResponse,
    SystemStatusResponse,
    TranscriptionResponse,
)
from app.speech.transcriber import speech_engine
from app.speech.tts import tts_engine
from app.utils.errors import JanVoiceError

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Basic application and database health check (does not claim AI is ready)."""
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        database_ready=check_db_health(),
    )


@router.get("/api/system/status", response_model=SystemStatusResponse)
def system_status() -> SystemStatusResponse:
    """Honest, detailed status of backend, SQLite, and local Whisper model."""
    return SystemStatusResponse(
        backend_ready=True,
        database_ready=check_db_health(),
        speech_model=speech_engine.get_status(),
        supported_languages=SUPPORTED_LANGUAGES,
        categories=CIVIC_CATEGORIES,
        demo_notice=(
            "JanVoice is a local hackathon prototype. Grievances are saved in a local "
            "SQLite demonstration database and are not submitted to any government portal."
        ),
    )


@router.post("/api/speech/transcribe", response_model=TranscriptionResponse)
async def transcribe_speech(
    audio: UploadFile = File(...),
    language: Optional[str] = Form(default=None),
) -> TranscriptionResponse:
    """Validate uploaded audio and transcribe it locally using faster-whisper."""
    content_type = (audio.content_type or "").split(";")[0].strip().lower()
    if content_type and not any(
        content_type.startswith(prefix) for prefix in settings.allowed_audio_mime_prefixes
    ):
        raise JanVoiceError(
            error_code="UNSUPPORTED_AUDIO_FORMAT",
            message=f"Unsupported audio format: {content_type}.",
            status_code=415,
            recoverable=True,
        )

    suffix = ".webm"
    if "wav" in content_type:
        suffix = ".wav"
    elif "ogg" in content_type:
        suffix = ".ogg"
    elif "mp4" in content_type:
        suffix = ".mp4"
    elif "mpeg" in content_type or "mp3" in content_type:
        suffix = ".mp3"

    temp_dir = Path(tempfile.gettempdir()) / "janvoice_audio"
    temp_dir.mkdir(parents=True, exist_ok=True)
    safe_path = temp_dir / f"{uuid.uuid4().hex}{suffix}"

    try:
        total_bytes = 0
        with safe_path.open("wb") as out_file:
            while True:
                chunk = await audio.read(65536)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > settings.max_audio_size_bytes:
                    raise JanVoiceError(
                        error_code="AUDIO_TOO_LARGE",
                        message="Audio recording exceeds the 15 MB limit. Please record a shorter message.",
                        status_code=413,
                        recoverable=True,
                    )
                out_file.write(chunk)

        if total_bytes < settings.min_audio_size_bytes:
            raise JanVoiceError(
                error_code="AUDIO_EMPTY",
                message="The recorded audio is empty. Please speak clearly and try again.",
                status_code=400,
                recoverable=True,
            )

        result = transcribe_audio(safe_path, language=language)
        return TranscriptionResponse(**result)
    finally:
        await audio.close()
        if safe_path.exists():
            try:
                safe_path.unlink()
            except OSError:
                pass


class TTSRequest(BaseModel):
    text: str
    language: str


@router.post("/api/speech/tts")
def synthesize_speech(request: TTSRequest) -> Response:
    """Synthesize Telugu or Malayalam text to WAV audio using local Piper TTS."""
    wav_bytes = tts_engine.synthesize_wav(request.text, request.language)
    return Response(content=wav_bytes, media_type="audio/wav")


@router.post("/api/agent/turn", response_model=AgentTurnResponse)
def agent_turn(request: AgentTurnRequest) -> AgentTurnResponse:
    """Process one turn of the stateful JanVoice grievance agent."""
    return grievance_agent.process_turn(request)


@router.get("/api/grievances/{reference_id}", response_model=GrievanceRecord)
def get_grievance(reference_id: str) -> GrievanceRecord:
    """Look up a saved demonstration grievance by its JanVoice reference ID."""
    record = track_grievance(reference_id)
    if not record:
        raise JanVoiceError(
            error_code="GRIEVANCE_NOT_FOUND",
            message=f"No demonstration grievance found for reference ID '{reference_id}'.",
            status_code=404,
            recoverable=True,
        )
    return GrievanceRecord(**record)
