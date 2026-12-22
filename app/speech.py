"""Speech-to-text and text-to-speech (OpenAI endpoints; swap this file to use Google/Azure/local Whisper)."""
import httpx
from . import config

VOCAB_HINT = "دکان، بکری، خریداری، ادھار، چینی، آٹا، چاول، کلو، روپے، حساب، اسٹاک، cheeni, atta, kilo, rupay, udhaar"

def transcribe(audio: bytes, filename="voice.ogg") -> str:
    # No language is forced: Whisper auto-detects (Urdu/Hindi/Punjabi/Pashto/Sindhi supported; Saraiki/Balochi
    # are handled best-effort as close Urdu/Punjabi/Sindhi - see docs/DESIGN.md "Language strategy").
    r = httpx.post("https://api.openai.com/v1/audio/transcriptions", timeout=60,
        headers={"Authorization": f"Bearer {config.OPENAI_KEY}"},
        files={"file": (filename, audio, "audio/ogg")},
        data={"model": "whisper-1", "prompt": VOCAB_HINT, "temperature": "0"})
    r.raise_for_status()
    return r.json()["text"].strip()

def synthesize(text: str) -> bytes:
    r = httpx.post("https://api.openai.com/v1/audio/speech", timeout=60,
        headers={"Authorization": f"Bearer {config.OPENAI_KEY}"},
        json={"model": "gpt-4o-mini-tts", "voice": "alloy", "input": text, "response_format": "opus",
              "instructions": "Speak slowly and clearly, in the same language as the text, like a polite helper."})
    r.raise_for_status()
    return r.content  # OGG/Opus - playable as a WhatsApp voice note
