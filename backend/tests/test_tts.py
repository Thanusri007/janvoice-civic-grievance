"""Duration-based TTS tests — verify audio is non-silent and proportional to input length."""

import io
import struct
import wave
from unittest.mock import MagicMock, patch

import pytest

from app.speech.tts import tts_engine, _LENGTH_SCALE, _SENTENCE_SILENCE_SEC
from app.utils.errors import JanVoiceError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_pcm(num_samples: int, amplitude: int = 8000) -> bytes:
    """Return 16-bit signed little-endian PCM with a constant tone."""
    import math
    frames = bytearray()
    for i in range(num_samples):
        val = int(amplitude * math.sin(2.0 * math.pi * 440.0 * i / 22050))
        frames.extend(struct.pack("<h", val))
    return bytes(frames)


def _make_fake_synthesize(num_samples: int):
    """Return a mock synthesize_stream_raw that yields one chunk of real PCM."""
    def fake_stream(_text, length_scale=None, noise_scale=None, noise_w=None, sentence_silence=None):
        yield _make_pcm(num_samples)
    return fake_stream


def _wav_duration(wav_bytes: bytes) -> float:
    with wave.open(io.BytesIO(wav_bytes)) as wf:
        return wf.getnframes() / wf.getframerate()


# ---------------------------------------------------------------------------
# Unit tests (mocked synthesis — no model files required)
# ---------------------------------------------------------------------------

def test_tts_rejects_empty_text():
    with pytest.raises(JanVoiceError) as exc:
        tts_engine.synthesize_wav("   ", "te")
    assert exc.value.error_code == "TTS_EMPTY_TEXT"


def test_tts_rejects_unsupported_language():
    with pytest.raises(JanVoiceError) as exc:
        tts_engine.synthesize_wav("hello", "fr")
    assert exc.value.error_code == "TTS_UNSUPPORTED_LANGUAGE"


def test_tts_rejects_silent_pcm_output():
    mock_voice = MagicMock()
    mock_voice.synthesize_stream_raw.return_value = iter([b"\x00\x00" * 1000])
    mock_voice.config.sample_rate = 22050

    with patch.object(tts_engine, "_load_voice", return_value=mock_voice):
        with pytest.raises(JanVoiceError) as exc:
            tts_engine.synthesize_wav("మా గ్రామంలో తాగునీరు లేదు", "te")
        assert exc.value.error_code == "TTS_SILENT_AUDIO"


def test_tts_rejects_empty_pcm_output():
    mock_voice = MagicMock()
    mock_voice.synthesize_stream_raw.return_value = iter([])
    mock_voice.config.sample_rate = 22050

    with patch.object(tts_engine, "_load_voice", return_value=mock_voice):
        with pytest.raises(JanVoiceError) as exc:
            tts_engine.synthesize_wav("test", "ml")
        assert exc.value.error_code == "TTS_SILENT_AUDIO"


def test_tts_returns_valid_wav_with_nonzero_pcm():
    num_samples = 22050  # 1 second at 22050 Hz
    mock_voice = MagicMock()
    mock_voice.synthesize_stream_raw.side_effect = _make_fake_synthesize(num_samples)
    mock_voice.config.sample_rate = 22050

    with patch.object(tts_engine, "_load_voice", return_value=mock_voice):
        wav_bytes = tts_engine.synthesize_wav("మా గ్రామంలో తాగునీరు లేదు", "te")

    assert len(wav_bytes) > 44, "WAV file is smaller than a valid header"
    with wave.open(io.BytesIO(wav_bytes)) as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 22050
        assert wf.getnframes() == num_samples
    duration = _wav_duration(wav_bytes)
    assert 0.9 <= duration <= 1.1, f"Expected ~1s, got {duration:.2f}s"


def test_tts_all_chunks_collected_longer_text():
    """Verify that multiple stream chunks are all concatenated (no truncation)."""
    chunk_a = _make_pcm(11025)   # 0.5s
    chunk_b = _make_pcm(22050)   # 1.0s

    mock_voice = MagicMock()
    mock_voice.synthesize_stream_raw.return_value = iter([chunk_a, chunk_b])
    mock_voice.config.sample_rate = 22050

    with patch.object(tts_engine, "_load_voice", return_value=mock_voice):
        wav_bytes = tts_engine.synthesize_wav("ഞങ്ങളുടെ ഗ്രാമത്തിൽ കുടിവെള്ളം ഇല്ല", "ml")

    duration = _wav_duration(wav_bytes)
    assert 1.4 <= duration <= 1.6, f"Expected ~1.5s (all chunks), got {duration:.2f}s"


def test_tts_longer_text_produces_longer_audio():
    """Duration must increase proportionally with input length."""
    short_pcm = _make_pcm(11025)   # 0.5s
    long_pcm = _make_pcm(44100)    # 2.0s

    mock_voice = MagicMock()
    mock_voice.config.sample_rate = 22050

    with patch.object(tts_engine, "_load_voice", return_value=mock_voice):
        mock_voice.synthesize_stream_raw.return_value = iter([short_pcm])
        wav_short = tts_engine.synthesize_wav("నీరు లేదు", "te")

        mock_voice.synthesize_stream_raw.return_value = iter([long_pcm])
        wav_long = tts_engine.synthesize_wav(
            "మా గ్రామంలో మూడు రోజులుగా తాగునీరు రావడం లేదు. గ్రామ పంచాయతీ చర్యలు తీసుకోవాలి.",
            "te",
        )

    dur_short = _wav_duration(wav_short)
    dur_long = _wav_duration(wav_long)
    assert dur_long > dur_short, (
        f"Longer text must produce longer audio: short={dur_short:.2f}s long={dur_long:.2f}s"
    )


def test_tts_wav_duration_helper():
    num_samples = 22050
    mock_voice = MagicMock()
    mock_voice.synthesize_stream_raw.side_effect = _make_fake_synthesize(num_samples)
    mock_voice.config.sample_rate = 22050

    with patch.object(tts_engine, "_load_voice", return_value=mock_voice):
        wav_bytes = tts_engine.synthesize_wav("test", "te")

    duration = tts_engine._wav_duration_seconds(wav_bytes)
    assert 0.9 <= duration <= 1.1


# ---------------------------------------------------------------------------
# Real model integration test (skipped when models are not installed)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(
    not (tts_engine.is_voice_installed("te") and tts_engine.is_voice_installed("ml")),
    reason="Real Piper voices not installed in models/tts/",
)
class TestRealPiperSynthesis:
    """These tests require the actual downloaded ONNX models."""

    SHORT_TE = "నీరు లేదు"
    MED_TE = "మా గ్రామంలో తాగునీరు రావడం లేదు"
    LONG_TE = (
        "మా గ్రామంలో మూడు రోజులుగా తాగునీరు రావడం లేదు. "
        "పైప్‌లైన్ పాడైపోయింది. గ్రామ పంచాయతీ వారు వెంటనే చర్యలు తీసుకోవాలని విజ్ఞప్తి."
    )

    SHORT_ML = "വെള്ളം ഇല്ല"
    MED_ML = "ഞങ്ങളുടെ ഗ്രാമത്തിൽ കുടിവെള്ളം ഇല്ല"
    LONG_ML = (
        "ഞങ്ങളുടെ ഗ്രാമത്തിൽ മൂന്ന് ദിവസമായി കുടിവെള്ളം ലഭിക്കുന്നില്ല. "
        "പൈപ്പ് ലൈൻ തകർന്നു. ഗ്രാമ പഞ്ചായത്ത് ഉടൻ നടപടിയെടുക്കണം."
    )

    def _assert_valid_nonsilent_wav(self, wav_bytes: bytes, label: str) -> float:
        assert len(wav_bytes) > 44, f"[{label}] WAV too small: {len(wav_bytes)} bytes"
        with wave.open(io.BytesIO(wav_bytes)) as wf:
            frames = wf.readframes(wf.getnframes())
            sr = wf.getframerate()
            n = wf.getnframes()
        samples = struct.unpack(f"<{n}h", frames[:n * 2])
        peak = max(abs(s) for s in samples)
        assert peak > 0, f"[{label}] Audio is silent (peak=0)"
        duration = n / sr
        assert duration > 0.1, f"[{label}] Duration too short: {duration:.3f}s"
        return duration

    def test_telugu_short(self):
        wav = tts_engine.synthesize_wav(self.SHORT_TE, "te")
        dur = self._assert_valid_nonsilent_wav(wav, "te-short")
        print(f"[te-short] duration={dur:.2f}s bytes={len(wav)}")

    def test_telugu_medium(self):
        wav = tts_engine.synthesize_wav(self.MED_TE, "te")
        dur = self._assert_valid_nonsilent_wav(wav, "te-medium")
        print(f"[te-medium] duration={dur:.2f}s bytes={len(wav)}")

    def test_telugu_long(self):
        wav = tts_engine.synthesize_wav(self.LONG_TE, "te")
        dur = self._assert_valid_nonsilent_wav(wav, "te-long")
        print(f"[te-long] duration={dur:.2f}s bytes={len(wav)}")

    def test_telugu_duration_proportional(self):
        wav_s = tts_engine.synthesize_wav(self.SHORT_TE, "te")
        wav_l = tts_engine.synthesize_wav(self.LONG_TE, "te")
        dur_s = tts_engine._wav_duration_seconds(wav_s)
        dur_l = tts_engine._wav_duration_seconds(wav_l)
        assert dur_l > dur_s, f"Long te must be longer: {dur_s:.2f}s vs {dur_l:.2f}s"

    def test_malayalam_short(self):
        wav = tts_engine.synthesize_wav(self.SHORT_ML, "ml")
        dur = self._assert_valid_nonsilent_wav(wav, "ml-short")
        print(f"[ml-short] duration={dur:.2f}s bytes={len(wav)}")

    def test_malayalam_medium(self):
        wav = tts_engine.synthesize_wav(self.MED_ML, "ml")
        dur = self._assert_valid_nonsilent_wav(wav, "ml-medium")
        print(f"[ml-medium] duration={dur:.2f}s bytes={len(wav)}")

    def test_malayalam_long(self):
        wav = tts_engine.synthesize_wav(self.LONG_ML, "ml")
        dur = self._assert_valid_nonsilent_wav(wav, "ml-long")
        print(f"[ml-long] duration={dur:.2f}s bytes={len(wav)}")

    def test_malayalam_duration_proportional(self):
        wav_s = tts_engine.synthesize_wav(self.SHORT_ML, "ml")
        wav_l = tts_engine.synthesize_wav(self.LONG_ML, "ml")
        dur_s = tts_engine._wav_duration_seconds(wav_s)
        dur_l = tts_engine._wav_duration_seconds(wav_l)
        assert dur_l > dur_s, f"Long ml must be longer: {dur_s:.2f}s vs {dur_l:.2f}s"
