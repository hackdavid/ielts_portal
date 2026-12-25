# Stored demo media

`media/seed/` holds every recording and image used by the seeded question bank, and
`manifest.json` lists them. `manage.py populate` registers them as `Asset` rows, so
nothing is generated while students use the site.

- Audio: Kokoro v1.0 text-to-speech (Apache 2.0), British and American voices.
- Charts and maps: drawn with matplotlib from the numbers in the question.

After changing or adding content, run `KOKORO_DIR=<model folder> uv run --with kokoro-onnx
python manage.py build_seed_media` (needs ffmpeg), then `manage.py populate`. Without
`KOKORO_DIR` the Piper or espeak-ng voices are used.
