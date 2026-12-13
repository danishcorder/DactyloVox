"""Neural text-to-speech via edge-tts (Microsoft neural voices, incl. Urdu)."""
import edge_tts

VOICES = {"en": "en-US-AriaNeural", "ur": "ur-PK-UzmaNeural"}


async def synth(text, lang="en"):
    buf = bytearray()
    async for chunk in edge_tts.Communicate(text[:400], VOICES.get(lang[:2], VOICES["en"])).stream():
        if chunk["type"] == "audio":
            buf += chunk["data"]
    if not buf:
        raise RuntimeError("no audio produced")
    return bytes(buf)
