# JanVoice — Your Voice, Your Grievance

**Voice-First Multilingual Civic Grievance Filing Agent (100% Local, Zero Paid APIs)**

> **Disclaimer:** JanVoice is a student hackathon prototype. Confirmed grievances are saved in a **local SQLite demonstration database** (`data/janvoice.db`). They are **not** automatically submitted to any real government portal, department, or authority.

## 1. Problem & Target Users
Many citizens—including rural residents, elderly citizens, people with low literacy, and people with visual or motor disabilities—find long English government forms difficult to complete. JanVoice lets citizens speak their civic problem in their preferred regional language, answers one follow-up question at a time, lets them review and edit the summary, and saves a trackable demonstration reference ID.

## 2. Architecture (100% Local, Zero Paid APIs)
```text
Browser (Next.js + React + MediaRecorder + optional SpeechSynthesis)
   │
   ├── POST /api/speech/transcribe (FormData audio) ──► FastAPI ──► PyAV + faster-whisper (CPU INT8)
   ├── POST /api/agent/turn (JSON) ───────────────────► FastAPI ──► Deterministic State Machine ──► SQLite
   ├── GET  /api/grievances/{reference_id} ───────────► FastAPI ──► SQLite
   └── GET  /api/system/status ───────────────────────► FastAPI ──► Honest Model & DB Readiness
```

- **No Gemini, OpenAI, Claude, or cloud AI APIs.**
- **No API keys, no `.env` secrets, no billing accounts.**
- **Local Speech-to-Text:** `Systran/faster-whisper-small` running on CPU with `int8` quantization.

## 3. Supported Languages
1. Telugu (`te` — తెలుగు)
2. English (`en` — English)
3. Hindi (`hi` — हिन्दी)
4. Tamil (`ta` — தமிழ்)
5. Malayalam (`ml` — മലയാളം)

## 4. Quick Start (Windows PowerShell)
```powershell
cd C:\Users\graje\.gemini\antigravity\scratch\JanVoice_Rebuild
.\scripts\setup.ps1
.\scripts\start.ps1
```
Open **http://localhost:3000** in Chrome or Edge.
To stop:
```powershell
.\scripts\stop.ps1
```

## 5. Docker Compose (Optional)
```powershell
python scripts/download_model.py
docker compose up --build
```

## 5. Docker Compose Setup (Recommended)

### Requirements
- Docker Desktop on Windows or Docker Engine with Docker Compose.
- Internet connection for the first startup.
- Sufficient free disk space for the speech models.

### Start the complete application

From the project root, run:

```bash
docker compose up --build
```

On the first startup, Docker automatically downloads the required local speech models:

1. **Whisper:** `Systran/faster-whisper-small` for speech-to-text.
2. **Telugu Piper:** `te_IN-venkatesh-medium` for voice responses.
3. **Malayalam Piper:** `ml_IN-arjun-medium` for voice responses.

The `model-setup` service downloads and verifies all three models before the backend starts. The frontend starts after the backend becomes healthy.

No API keys, paid AI services, or `.env` file are required.

Downloaded models are stored locally in the `models/` directory and are excluded from GitHub. They are reused on subsequent startups.

### Access JanVoice

- Frontend: http://localhost:3000
- Backend health: http://localhost:8000/health

### Stop the application

```bash
docker compose down
```

### Troubleshooting model downloads

To inspect model setup logs:

```bash
docker compose logs model-setup
```

If a model download fails because of an internet or connection issue, resolve it and run Docker Compose again.

## 6. Running Tests
Backend:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Frontend:
```powershell
cd frontend
npm test
npm run build
```

## 7. Local Piper TTS Voices (Telugu & Malayalam)
- **Source**: `rhasspy/piper-voices` on Hugging Face
- **Telugu**: `te_IN-venkatesh-medium` (`models/tts/te_IN-venkatesh-medium/`)
- **Malayalam**: `ml_IN-arjun-medium` (`models/tts/ml_IN-arjun-medium/`)
- **License & Attribution**: Each voice's original `MODEL_CARD` is downloaded and preserved beside the `.onnx` and `.onnx.json` files. Review those `MODEL_CARD` files for exact license and attribution requirements.

## 8. Privacy & Security
- Raw audio recordings are processed in temporary files and deleted immediately after transcription.
- No Aadhaar numbers, OTPs, or passwords are requested.
- SQLite database (`data/janvoice.db`) persists across restarts. Back it up by copying `data/janvoice.db`.
