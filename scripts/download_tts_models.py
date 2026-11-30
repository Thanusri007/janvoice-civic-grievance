"""One-time downloader for local Piper TTS ONNX voices (Telugu & Malayalam)."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TTS_DIR = PROJECT_ROOT / "models" / "tts"
REPO_ID = "rhasspy/piper-voices"

VOICES = {
    "te_IN-venkatesh-medium": "te/te_IN/venkatesh/medium",
    "ml_IN-arjun-medium": "ml/ml_IN/arjun/medium",
}


def is_voice_ready(voice_name: str) -> bool:
    vdir = TTS_DIR / voice_name
    onnx = vdir / f"{voice_name}.onnx"
    cfg = vdir / f"{voice_name}.onnx.json"
    card = vdir / "MODEL_CARD"
    return (
        onnx.exists()
        and onnx.stat().st_size > 0
        and cfg.exists()
        and cfg.stat().st_size > 0
        and card.exists()
        and card.stat().st_size > 0
    )


def main() -> int:
    TTS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        from huggingface_hub import hf_hub_download
    except ImportError as exc:
        print(f"[ERROR] huggingface_hub is required: {exc}", file=sys.stderr)
        return 1

    for voice_name, hf_subpath in VOICES.items():
        if is_voice_ready(voice_name):
            print(f"[OK] Piper voice already installed: {voice_name}")
            continue

        vdir = TTS_DIR / voice_name
        vdir.mkdir(parents=True, exist_ok=True)
        print(f"[INFO] Downloading {voice_name} to {vdir} ...")
        try:
            files_to_fetch = [
                (f"{hf_subpath}/{voice_name}.onnx", f"{voice_name}.onnx"),
                (f"{hf_subpath}/{voice_name}.onnx.json", f"{voice_name}.onnx.json"),
                (f"{hf_subpath}/MODEL_CARD", "MODEL_CARD"),
            ]
            for remote_filename, local_filename in files_to_fetch:
                hf_hub_download(
                    repo_id=REPO_ID,
                    filename=remote_filename,
                    local_dir=str(vdir),
                    local_dir_use_symlinks=False,
                )
                nested = vdir / remote_filename
                flat = vdir / local_filename
                if nested.exists() and not flat.exists():
                    nested.replace(flat)
        except Exception as exc:
            print(f"[ERROR] Failed to download {voice_name}: {exc}", file=sys.stderr)
            return 1

        if not is_voice_ready(voice_name):
            print(f"[ERROR] Verification failed for {voice_name}", file=sys.stderr)
            return 1
        print(f"[OK] Installed {voice_name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
