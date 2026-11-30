"""One-time downloader for the local Systran/faster-whisper-small model."""

import sys
from pathlib import Path

MODEL_ID = "Systran/faster-whisper-small"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
TARGET_DIR = PROJECT_ROOT / "models" / "faster-whisper-small"
REQUIRED_FILES = ["model.bin", "config.json", "tokenizer.json"]


def is_installed(target_dir: Path) -> bool:
    return target_dir.exists() and all(
        (target_dir / f).exists() and (target_dir / f).stat().st_size > 0
        for f in REQUIRED_FILES
    )


def main() -> int:
    if is_installed(TARGET_DIR):
        print(f"[OK] Local Whisper model already installed at: {TARGET_DIR}")
        return 0

    TARGET_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[INFO] Downloading {MODEL_ID} to {TARGET_DIR} (one-time setup, no API key required)...")
    try:
        from huggingface_hub import snapshot_download

        snapshot_download(
            repo_id=MODEL_ID,
            local_dir=str(TARGET_DIR),
        )
    except Exception as exc:
        print(f"[ERROR] Model download failed: {exc}", file=sys.stderr)
        return 1

    if not is_installed(TARGET_DIR):
        print("[ERROR] Download finished but required model files are missing or empty.", file=sys.stderr)
        return 1

    print(f"[OK] Successfully installed {MODEL_ID} at {TARGET_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
