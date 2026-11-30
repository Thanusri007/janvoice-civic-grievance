"""Application configuration for JanVoice (100% local, zero paid APIs)."""

from pathlib import Path
from typing import Dict, List
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_MODELS_DIR = BASE_DIR / "models"
DEFAULT_DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    app_name: str = "JanVoice"
    app_version: str = "1.0.0"
    host: str = "127.0.0.1"
    port: int = 8000

    # Local Whisper configuration (CPU + INT8, no GPU or cloud API required)
    whisper_model_name: str = "Systran/faster-whisper-small"
    whisper_model_dir: str = str(DEFAULT_MODELS_DIR / "faster-whisper-small")
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    max_concurrent_transcriptions: int = 1

    # Local Piper TTS configuration (CPU ONNX, no GPU or cloud API required)
    tts_models_dir: str = str(DEFAULT_MODELS_DIR / "tts")

    # Audio upload limits
    max_audio_size_bytes: int = 15 * 1024 * 1024  # 15 MB
    min_audio_size_bytes: int = 256
    allowed_audio_mime_prefixes: List[str] = [
        "audio/webm",
        "audio/ogg",
        "audio/wav",
        "audio/x-wav",
        "audio/mp4",
        "audio/mpeg",
        "audio/mp3",
    ]

    # SQLite database path
    database_path: str = str(DEFAULT_DATA_DIR / "janvoice.db")

    # CORS origins for local Next.js frontend
    cors_origins: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    model_config = {
        "env_prefix": "JANVOICE_",
        "extra": "ignore",
    }


settings = Settings()

SUPPORTED_LANGUAGES: Dict[str, Dict[str, str]] = {
    "te": {"code": "te", "name": "Telugu", "native_name": "తెలుగు", "bcp47": "te-IN"},
    "en": {"code": "en", "name": "English", "native_name": "English", "bcp47": "en-IN"},
    "hi": {"code": "hi", "name": "Hindi", "native_name": "हिन्दी", "bcp47": "hi-IN"},
    "ta": {"code": "ta", "name": "Tamil", "native_name": "தமிழ்", "bcp47": "ta-IN"},
    "ml": {"code": "ml", "name": "Malayalam", "native_name": "മലയാളം", "bcp47": "ml-IN"},
}

CIVIC_CATEGORIES: List[str] = [
    "Drinking water",
    "Roads and potholes",
    "Streetlights",
    "Electricity",
    "Garbage and sanitation",
    "Drainage",
    "Public infrastructure",
    "Other",
]
