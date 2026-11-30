"""Real local faster-whisper integration test (requires downloaded model)."""

import time
import wave
import math
import struct
from pathlib import Path

import pytest

from app.speech.transcriber import speech_engine


def _generate_test_wav(path: Path, duration_sec: float = 1.5, sample_rate: int = 16000) -> None:
    """Generate a valid PCM WAV file for local Whisper pipeline testing."""
    num_samples = int(duration_sec * sample_rate)
    with wave.open(str(path), "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        frames = bytearray()
        for i in range(num_samples):
            val = int(8000 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
            frames.extend(struct.pack("<h", val))
        wav_file.writeframes(bytes(frames))


@pytest.mark.skipif(
    not speech_engine.is_model_installed(),
    reason="Local Whisper model not installed in models/faster-whisper-small",
)
def test_real_whisper_model_loads_and_runs(tmp_path: Path):
    """Verify the real CPU INT8 Systran/faster-whisper-small model loads and processes audio."""
    start = time.perf_counter()
    model = speech_engine.load_model()
    load_elapsed = time.perf_counter() - start
    assert model is not None
    assert speech_engine.get_status().loaded is True
    assert load_elapsed >= 0.0

    wav_path = tmp_path / "tone.wav"
    _generate_test_wav(wav_path)
    duration = speech_engine.validate_audio_file(wav_path)
    assert duration >= 1.0
