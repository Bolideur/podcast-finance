"""Synthèse vocale française gratuite avec edge-tts ; les morceaux MP3 sont concaténés en un seul fichier."""
import asyncio
import os
from pathlib import Path

import edge_tts
import edge_tts.network

# edge-tts ne fait confiance qu'à certifi : on ajoute le CA du proxy de l'environnement cloud s'il existe.
if os.environ.get("SSL_CERT_FILE"):
    edge_tts.network.SSL_CTX.load_verify_locations(os.environ["SSL_CERT_FILE"])

VOICE = "fr-FR-HenriNeural"
BITRATE = 48_000  # format par défaut d'edge-tts : audio-24khz-48kbitrate-mono-mp3


def split_text(text: str, max_chars: int = 3000) -> list[str]:
    """Découpe par paragraphes, puis par phrases si un paragraphe dépasse max_chars."""
    chunks, cur = [], ""
    pieces = []
    for para in [p.strip() for p in text.split("\n") if p.strip()]:
        if len(para) <= max_chars:
            pieces.append(para)
        else:
            pieces.extend(s.strip() + "." for s in para.split(".") if s.strip())
    for p in pieces:
        if cur and len(cur) + len(p) + 1 > max_chars:
            chunks.append(cur)
            cur = p
        else:
            cur = f"{cur}\n{p}" if cur else p
    if cur:
        chunks.append(cur)
    return chunks


async def _speak(chunk: str, voice: str) -> bytes:
    audio = b""
    async for msg in edge_tts.Communicate(chunk, voice).stream():
        if msg["type"] == "audio":
            audio += msg["data"]
    return audio


def synthesize(text: str, out_path: Path, voice: str = VOICE) -> float:
    """Écrit le MP3 et renvoie sa durée en secondes."""
    audio = b"".join(asyncio.run(_speak(c, voice)) for c in split_text(text))
    if not audio:
        raise RuntimeError("edge-tts n'a renvoyé aucun son")
    out_path.write_bytes(audio)
    return len(audio) * 8 / BITRATE
