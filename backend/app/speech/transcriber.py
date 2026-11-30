"""Local speech-to-text engine powered by faster-whisper (CPU + INT8)."""

import logging
import threading
from pathlib import Path
from typing import Any, Dict, Optional

import av

from app.config import SUPPORTED_LANGUAGES, settings
from app.schemas.models import ModelStatus
from app.utils.errors import JanVoiceError

logger = logging.getLogger(__name__)


class LocalSpeechEngine:
    """Singleton-style local Whisper transcription service."""

    def __init__(self) -> None:
        self._model: Any = None
        self._lock = threading.Lock()
        self._semaphore = threading.Semaphore(settings.max_concurrent_transcriptions)
        self._loading = False
        self._last_error: Optional[str] = None

    def is_model_installed(self) -> bool:
        """Check whether required local Whisper model files exist on disk."""
        model_path = Path(settings.whisper_model_dir)
        if not model_path.exists() or not model_path.is_dir():
            return False
        required_files = ["model.bin", "config.json", "tokenizer.json"]
        return all((model_path / fname).exists() for fname in required_files)

    def get_status(self) -> ModelStatus:
        """Return honest, real-time model readiness status."""
        return ModelStatus(
            model_name=settings.whisper_model_name,
            model_dir=settings.whisper_model_dir,
            installed=self.is_model_installed(),
            loaded=self._model is not None,
            loading=self._loading,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
            error=self._last_error,
        )

    def load_model(self) -> Any:
        """Load the local faster-whisper model once and reuse it."""
        if self._model is not None:
            return self._model

        with self._lock:
            if self._model is not None:
                return self._model

            if not self.is_model_installed():
                self._last_error = (
                    f"Local speech model not found at {settings.whisper_model_dir}. "
                    "Run scripts/download_model.py or scripts/setup.ps1 first."
                )
                raise JanVoiceError(
                    error_code="MODEL_NOT_INSTALLED",
                    message=self._last_error,
                    status_code=503,
                    recoverable=True,
                    action="Run python scripts/download_model.py to download the local Whisper model.",
                )

            self._loading = True
            self._last_error = None
            try:
                from faster_whisper import WhisperModel

                logger.info(
                    "Loading local Whisper model from %s (device=%s, compute_type=%s)",
                    settings.whisper_model_dir,
                    settings.whisper_device,
                    settings.whisper_compute_type,
                )
                self._model = WhisperModel(
                    settings.whisper_model_dir,
                    device=settings.whisper_device,
                    compute_type=settings.whisper_compute_type,
                    local_files_only=True,
                )
                return self._model
            except Exception as exc:
                self._last_error = f"Failed to load local Whisper model: {exc}"
                logger.exception("Whisper model load failed")
                raise JanVoiceError(
                    error_code="MODEL_LOAD_FAILED",
                    message="Local speech model could not be loaded.",
                    status_code=500,
                    recoverable=False,
                    action="Verify model files in models/faster-whisper-small and available RAM.",
                ) from exc
            finally:
                self._loading = False

    def validate_audio_file(self, file_path: Path) -> float:
        """Decode audio header/frames with PyAV to ensure valid, non-empty audio."""
        if not file_path.exists() or file_path.stat().st_size < settings.min_audio_size_bytes:
            raise JanVoiceError(
                error_code="AUDIO_EMPTY",
                message="The recorded audio is empty or too short. Please speak again.",
                status_code=400,
                recoverable=True,
                action="Record at least 1 second of clear speech.",
            )

        try:
            with av.open(str(file_path)) as container:
                audio_streams = [s for s in container.streams if s.type == "audio"]
                if not audio_streams:
                    raise JanVoiceError(
                        error_code="UNSUPPORTED_AUDIO_FORMAT",
                        message="No audio stream found in the uploaded recording.",
                        status_code=400,
                        recoverable=True,
                    )
                frame_count = 0
                for frame in container.decode(audio=0):
                    frame_count += 1
                    if frame_count >= 1:
                        break
                if frame_count == 0:
                    raise JanVoiceError(
                        error_code="AUDIO_EMPTY",
                        message="The audio recording contains no decodable sound frames.",
                        status_code=400,
                        recoverable=True,
                    )
                duration = 0.0
                if container.duration is not None:
                    duration = float(container.duration) / 1_000_000.0
                return max(duration, 0.0)
        except JanVoiceError:
            raise
        except Exception as exc:
            logger.warning("PyAV audio validation failed: %s", exc)
            raise JanVoiceError(
                error_code="CORRUPT_AUDIO",
                message="The uploaded audio could not be decoded. Please record again.",
                status_code=400,
                recoverable=True,
            ) from exc

    def transcribe_file(self, file_path: Path, language: Optional[str] = None) -> Dict[str, Any]:
        """Transcribe a validated audio file using the local Whisper model."""
        duration_hint = self.validate_audio_file(file_path)

        lang_code = language if language in SUPPORTED_LANGUAGES else None
        model = self.load_model()

        acquired = self._semaphore.acquire(timeout=30)
        if not acquired:
            raise JanVoiceError(
                error_code="TRANSCRIPTION_BUSY",
                message="Speech recognition is busy with another request. Please try again in a moment.",
                status_code=503,
                recoverable=True,
            )

        try:
            segments_gen, info = model.transcribe(
                str(file_path),
                language=lang_code,
                task="transcribe",  # Preserve original language, never translate to English
                beam_size=3,
                vad_filter=True,
            )
            # Materialize the generator completely before returning
            segments = list(segments_gen)
            transcript = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()

            if not transcript:
                raise JanVoiceError(
                    error_code="TRANSCRIPTION_EMPTY",
                    message="No speech was detected in the recording. Please speak clearly and try again.",
                    status_code=422,
                    recoverable=True,
                    action="Move closer to the microphone and speak again, or type/edit your response.",
                )

            detected_lang = getattr(info, "language", None) or lang_code or "en"
            lang_prob = float(getattr(info, "language_probability", 0.0) or 0.0)
            audio_duration = float(getattr(info, "duration", duration_hint) or duration_hint)

            return {
                "transcript": transcript,
                "language": detected_lang,
                "language_probability": round(lang_prob, 3),
                "duration_seconds": round(audio_duration, 2),
                "low_confidence": lang_prob > 0.0 and lang_prob < 0.55,
            }
        except JanVoiceError:
            raise
        except MemoryError as exc:
            logger.exception("Out of memory during local Whisper transcription")
            raise JanVoiceError(
                error_code="TRANSCRIPTION_OOM",
                message="Insufficient memory to process this audio. Try a shorter recording.",
                status_code=503,
                recoverable=True,
            ) from exc
        except Exception as exc:
            logger.exception("Local Whisper transcription failed")
            raise JanVoiceError(
                error_code="TRANSCRIPTION_FAILED",
                message="Local speech recognition failed. Please try recording again.",
                status_code=500,
                recoverable=True,
            ) from exc
        finally:
            self._semaphore.release()


speech_engine = LocalSpeechEngine()
