"""Generate the stored audio / images for new or changed seed content.

Only needed by content authors: the finished files are committed under
`data/media/seed/`. Voices: Kokoro when KOKORO_DIR has the model files and
`kokoro-onnx` is installed, else the Piper / espeak voices of the content app.
"""

import hashlib
import json
import os
import subprocess
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from catalog import seed_media
from catalog.demo import seed

FEMALE = [
    "bf_emma", "af_heart", "bf_isabella", "af_bella",
]  # fmt: skip
MALE = ["bm_george", "am_michael", "bm_fable", "am_fenrir"]
WOMEN = set(
    "Receptionist Maria Aisha Asha Maya Elena Sara Rita Leela Pooja Clerk Assistant "
    "Agent Librarian Rina Newsreader Presenter Tutor".split()
)
SOLO = ["bf_emma", "bm_george", "af_heart", "am_michael", "bf_isabella", "bm_fable"]
RATE = 24000


class Kokoro:
    def __init__(self, folder):
        from kokoro_onnx import Kokoro as Model

        self.model = Model(
            str(Path(folder) / "kokoro-v1.0.onnx"),
            str(Path(folder) / "voices-v1.0.bin"),
        )

    def speak(self, turns, key):
        import numpy as np

        names = list(dict.fromkeys(s for s, _ in turns if s != "BEEP"))
        cast, women, men = {}, iter(FEMALE), iter(MALE)
        for name in names:
            cast[name] = next(women if name in WOMEN else men)
        if len(names) == 1:
            pick = SOLO[int(key[:4], 16) % len(SOLO)]
            women_first = names[0] in WOMEN
            if names[0] in ("Speaker", "Lecturer") or women_first == (pick[1] == "f"):
                cast[names[0]] = pick
        gap = np.zeros(int(RATE * (0.35 if len(names) > 1 else 0.6)), dtype="float32")
        parts = [np.zeros(int(RATE * 0.4), dtype="float32")]
        for name, text in turns:
            if name == "BEEP":
                t = np.arange(int(RATE * 0.6)) / RATE
                parts.append((0.25 * np.sin(2 * np.pi * 880 * t)).astype("float32"))
                continue
            voice = cast[name]
            lang = "en-gb" if voice[0] == "b" else "en-us"
            speed = 0.92 if len(text.split()) > 60 else 0.96
            audio, _ = self.model.create(text, voice=voice, speed=speed, lang=lang)
            parts += [audio.astype("float32"), gap]
        pcm = np.concatenate(parts)
        pcm = (pcm / max(1e-6, float(abs(pcm).max())) * 0.89 * 32767).astype("<i2")
        mp3 = subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE),
             "-ac", "1", "-i", "pipe:0", "-b:a", "48k", "-f", "mp3", "pipe:1"],
            input=pcm.tobytes(), capture_output=True, check=True,
        ).stdout  # fmt: skip
        return mp3, int(len(pcm) / RATE * 1000), "kokoro", "kokoro-v1.0"


def fallback(turns, _key):
    from content.media.tts import synthesize

    turns = [{"speaker": s, "text": t} for s, t in turns if s != "BEEP"]
    data, _type, ext, ms, provider, model, _cast = synthesize(turns)
    if ext != "mp3":
        raise RuntimeError("ffmpeg is required to build MP3 files.")
    return data, ms, provider, model


class Command(BaseCommand):
    help = "Generate stored media for seed content that has none yet."

    def handle(self, *args, **options):
        with transaction.atomic():
            seed()
            missing = {key: (kind, spec) for kind, key, spec in seed.missing}
            transaction.set_rollback(True)
        self.stdout.write(f"{len(missing)} file(s) to build")
        folder = os.environ.get("KOKORO_DIR")
        speak = Kokoro(folder).speak if folder else fallback
        seed_media.SEED_DIR.mkdir(parents=True, exist_ok=True)
        rows = dict(seed_media.manifest())
        for n, (key, (kind, spec)) in enumerate(sorted(missing.items()), start=1):
            if kind == "image":
                data, width, height = seed_media.render_image(spec)
                row = {"file": f"{key}.png", "width": width, "height": height,
                       "provider": "matplotlib"}  # fmt: skip
            else:
                data, ms, provider, model = speak(spec, key)
                row = {"file": f"{key}.mp3", "duration_ms": ms, "provider": provider,
                       "model": model}  # fmt: skip
            (seed_media.SEED_DIR / row["file"]).write_bytes(data)
            rows[key] = {**row, "sha256": hashlib.sha256(data).hexdigest()}
            seed_media.MANIFEST.write_text(
                json.dumps(rows, indent=1, sort_keys=True), encoding="utf-8"
            )
            self.stdout.write(f"[{n}/{len(missing)}] {row['file']}")
