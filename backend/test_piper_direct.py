import io
import wave
import array
import math
from app.speech.tts import tts_engine

tests = {
    "te": "మా గ్రామంలో తాగునీరు లేదు",
    "ml": "ഞങ്ങളുടെ ഗ്രാമത്തിൽ കുടിവെള്ളം ഇല്ല",
}

for lang, text in tests.items():
    voice = tts_engine._load_voice(lang)

    direct_buffer = io.BytesIO()
    with wave.open(direct_buffer, "wb") as wav:
        voice.synthesize(text, wav)

    direct_wav = direct_buffer.getvalue()
    janvoice_wav = tts_engine.synthesize_wav(text, lang)

    print("\nLANGUAGE:", lang)

    for name, audio in [("Direct Piper", direct_wav), ("JanVoice", janvoice_wav)]:
        with wave.open(io.BytesIO(audio), "rb") as wav:
            raw = wav.readframes(wav.getnframes())
            samples = array.array("h")
            samples.frombytes(raw)

            peak = max(abs(x) for x in samples) if samples else 0
            rms = math.sqrt(sum(x*x for x in samples) / len(samples)) if samples else 0
            duration = wav.getnframes() / wav.getframerate()
            db = 20 * math.log10(peak / 32768) if peak else float("-inf")

            print(
                name,
                "| Duration:", round(duration, 2),
                "| Peak:", peak,
                "| RMS:", round(rms, 2),
                "| Volume dBFS:", round(db, 2)
            )
