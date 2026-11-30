"""Local Piper TTS engine for Telugu (te) and Malayalam (ml) on CPU."""

import io
import logging
import struct
import threading
import wave
from pathlib import Path
from typing import Any, Dict

from app.config import settings
from app.utils.errors import JanVoiceError

logger = logging.getLogger(__name__)

PIPER_VOICES: Dict[str, str] = {
    "te": "te_IN-venkatesh-medium",
    "ml": "ml_IN-arjun-medium",
}

# Sentence pause in seconds appended between sentences (Piper default is 0.0).
# A small value ensures the final sentence word doesn't get clipped.
_SENTENCE_SILENCE_SEC = 0.2
# Speaking rate scale: >1.0 is slower, <1.0 is faster. 1.4 gives clear, unhurried speech.
_LENGTH_SCALE = 1.4


class LocalTTSEngine:
    """Caches loaded PiperVoice instances and synthesizes WAV audio locally."""

    def __init__(self) -> None:
        self._voices: Dict[str, Any] = {}
        self._lock = threading.Lock()

    def _model_paths(self, language: str) -> tuple[Path, Path]:
        voice_name = PIPER_VOICES.get(language)
        if not voice_name:
            raise JanVoiceError(
                error_code="TTS_UNSUPPORTED_LANGUAGE",
                message=f"Local Piper TTS is configured for Telugu (te) and Malayalam (ml), not '{language}'.",
                status_code=400,
                recoverable=True,
            )
        base = Path(settings.tts_models_dir) / voice_name
        return base / f"{voice_name}.onnx", base / f"{voice_name}.onnx.json"

    def is_voice_installed(self, language: str) -> bool:
        if language not in PIPER_VOICES:
            return False
        onnx_path, json_path = self._model_paths(language)
        return (
            onnx_path.exists()
            and onnx_path.stat().st_size > 0
            and json_path.exists()
            and json_path.stat().st_size > 0
        )

    def _load_voice(self, language: str) -> Any:
        if language in self._voices:
            return self._voices[language]

        with self._lock:
            if language in self._voices:
                return self._voices[language]

            onnx_path, json_path = self._model_paths(language)
            if not self.is_voice_installed(language):
                voice_name = PIPER_VOICES[language]
                raise JanVoiceError(
                    error_code="TTS_MODEL_NOT_INSTALLED",
                    message=(
                        f"Local TTS voice '{voice_name}' is not installed. "
                        "Run python scripts/download_tts_models.py."
                    ),
                    status_code=503,
                    recoverable=True,
                    action="Run python scripts/download_tts_models.py to download Telugu and Malayalam voices.",
                )

            try:
                from piper.voice import PiperVoice

                logger.info("Loading Piper voice for %s from %s", language, onnx_path)
                voice = PiperVoice.load(
                    str(onnx_path),
                    config_path=str(json_path),
                    use_cuda=False,
                )
                self._voices[language] = voice
                logger.info("Piper voice for %s loaded successfully", language)
                return voice
            except Exception as exc:
                logger.exception("Failed to load Piper voice for %s", language)
                raise JanVoiceError(
                    error_code="TTS_LOAD_FAILED",
                    message=f"Could not load local TTS voice for '{language}'.",
                    status_code=500,
                    recoverable=False,
                ) from exc

    def synthesize_wav(self, text: str, language: str) -> bytes:
        """Synthesize text to WAV using the local Piper voice model.

        Uses synthesize_stream_raw() to collect every PCM chunk before
        writing the final WAV, which guarantees no audio is truncated.
        """
        clean_text = (text or "").strip()
        if not clean_text:
            raise JanVoiceError(
                error_code="TTS_EMPTY_TEXT",
                message="Cannot synthesize empty text.",
                status_code=400,
                recoverable=True,
            )

        voice = self._load_voice(language)

        try:
            # Collect every raw PCM chunk from the streaming generator before
            # writing the WAV header.  This prevents truncation if the caller
            # returns early or the generator is not fully consumed.
            raw_chunks = list(
                voice.synthesize_stream_raw(
                    clean_text,
                    length_scale=_LENGTH_SCALE,
                    noise_scale=0.667,
                    noise_w=0.8,
                    sentence_silence=_SENTENCE_SILENCE_SEC,
                )
            )
        except Exception as exc:
            logger.exception("Piper TTS stream synthesis failed for %s", language)
            raise JanVoiceError(
                error_code="TTS_SYNTHESIS_FAILED",
                message="Local speech synthesis failed.",
                status_code=500,
                recoverable=True,
            ) from exc

        # Flatten all chunks into one PCM bytes object
        pcm_data: bytes = b"".join(raw_chunks)

        if not pcm_data:
            raise JanVoiceError(
                error_code="TTS_SILENT_AUDIO",
                message=(
                    "No audio was generated. "
                    "eSpeak NG language data for this language may be missing in the container."
                ),
                status_code=500,
                recoverable=True,
            )

        # Validate peak amplitude on 16-bit little-endian signed PCM
        sample_count = len(pcm_data) // 2
        if sample_count > 0:
            samples = struct.unpack(f"<{sample_count}h", pcm_data[: sample_count * 2])
            peak = max(abs(s) for s in samples)
            if peak == 0:
                raise JanVoiceError(
                    error_code="TTS_SILENT_AUDIO",
                    message="Generated speech audio is silent (zero peak amplitude). "
                            "eSpeak NG language data for this voice may be missing.",
                    status_code=500,
                    recoverable=True,
                )

        # Retrieve sample rate and channel count from the loaded voice config
        sample_rate: int = getattr(voice.config, "sample_rate", 22050)
        num_channels: int = 1

        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav_file:
            wav_file.setnchannels(num_channels)
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm_data)

        wav_bytes = buf.getvalue()
        logger.info(
            "TTS (%s): %d chars → %d PCM samples → %.2f s → %d WAV bytes",
            language,
            len(clean_text),
            sample_count,
            sample_count / sample_rate,
            len(wav_bytes),
        )
        return wav_bytes

    def _wav_duration_seconds(self, wav_bytes: bytes) -> float:
        """Return the audio duration in seconds from raw WAV bytes (for tests)."""
        try:
            with wave.open(io.BytesIO(wav_bytes)) as wf:
                return wf.getnframes() / wf.getframerate()
        except Exception:
            return 0.0


tts_engine = LocalTTSEngine()
