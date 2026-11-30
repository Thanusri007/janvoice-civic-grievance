"""Backend automated tests for JanVoice (unit + API + mocked Whisper)."""

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database.db import init_db
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_janvoice.db"
    monkeypatch.setattr(settings, "database_path", str(db_file))
    init_db(str(db_file))
    with TestClient(app) as c:
        yield c


def test_health_endpoint(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database_ready"] is True


def test_system_status_reports_missing_model_safely(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(settings, "whisper_model_dir", str(tmp_path / "nonexistent_model"))
    res = client.get("/api/system/status")
    assert res.status_code == 200
    data = res.json()
    assert data["backend_ready"] is True
    assert data["speech_model"]["installed"] is False


def test_empty_audio_rejected(client: TestClient):
    res = client.post(
        "/api/speech/transcribe",
        files={"audio": ("empty.webm", b"", "audio/webm")},
        data={"language": "en"},
    )
    assert res.status_code == 400
    assert res.json()["detail"]["error_code"] == "AUDIO_EMPTY"


def test_invalid_mime_rejected(client: TestClient):
    res = client.post(
        "/api/speech/transcribe",
        files={"audio": ("doc.pdf", b"%PDF-1.4", "application/pdf")},
        data={"language": "en"},
    )
    assert res.status_code == 415
    assert res.json()["detail"]["error_code"] == "UNSUPPORTED_AUDIO_FORMAT"


def test_mocked_whisper_transcription_success(client: TestClient):
    fake_result = {
        "transcript": "There is no drinking water in my village for three days.",
        "language": "en",
        "language_probability": 0.96,
        "duration_seconds": 3.2,
        "low_confidence": False,
    }
    with patch("app.api.routes.transcribe_audio", return_value=fake_result):
        res = client.post(
            "/api/speech/transcribe",
            files={"audio": ("sample.webm", b"0" * 512, "audio/webm")},
            data={"language": "en"},
        )
    assert res.status_code == 200
    assert res.json()["transcript"] == fake_result["transcript"]


def test_agent_full_stateful_flow_and_tracking(client: TestClient):
    # 1. Start session
    r1 = client.post("/api/agent/turn", json={"language": "en", "action": "start"})
    assert r1.status_code == 200
    sid = r1.json()["session_id"]
    assert r1.json()["state"] == "COLLECTING_COMPLAINT"

    # 2. Provide complaint (auto-classifies Drinking water)
    r2 = client.post(
        "/api/agent/turn",
        json={
            "session_id": sid,
            "language": "en",
            "action": "message",
            "user_input": "No drinking water in our village for 3 days.",
        },
    )
    assert r2.status_code == 200
    assert r2.json()["draft"]["category"] == "Drinking water"
    assert r2.json()["state"] == "COLLECTING_STATE"

    # 3. Provide state, district, village
    r3 = client.post(
        "/api/agent/turn",
        json={"session_id": sid, "language": "en", "action": "message", "user_input": "Telangana"},
    )
    assert r3.json()["state"] == "COLLECTING_DISTRICT"

    r4 = client.post(
        "/api/agent/turn",
        json={"session_id": sid, "language": "en", "action": "message", "user_input": "Nalgonda"},
    )
    assert r4.json()["state"] == "COLLECTING_VILLAGE"

    r5 = client.post(
        "/api/agent/turn",
        json={"session_id": sid, "language": "en", "action": "message", "user_input": "Chityal"},
    )
    assert r5.json()["ready_for_confirmation"] is True

    # 4. Correct village field
    r6 = client.post(
        "/api/agent/turn",
        json={
            "session_id": sid,
            "language": "en",
            "action": "update_field",
            "field_name": "village",
            "field_value": "Chityal Ward 2",
        },
    )
    assert r6.json()["draft"]["village"] == "Chityal Ward 2"

    # 5. Explicit confirmation
    r7 = client.post(
        "/api/agent/turn",
        json={"session_id": sid, "language": "en", "action": "confirm"},
    )
    assert r7.status_code == 200
    assert r7.json()["state"] == "SAVED"
    ref_id = r7.json()["reference_id"]
    assert ref_id.startswith("JV-")

    # 6. Track grievance by reference ID
    r8 = client.get(f"/api/grievances/{ref_id}")
    assert r8.status_code == 200
    assert r8.json()["village"] == "Chityal Ward 2"
