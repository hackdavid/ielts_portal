"""Pre-generated media for the seeded bank.

Every recording / image is identified by a hash of its spec. The files live in
`data/media/seed/` (committed) and are registered as `Asset` rows by `populate`,
so nothing is generated while students use the site. `build_seed_media` fills in
files for new or changed content.
"""

import hashlib
import json
import re
from functools import lru_cache

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from .models import Asset

SEED_DIR = settings.BASE_DIR / "data" / "media" / "seed"
MANIFEST = SEED_DIR / "manifest.json"


def media_key(kind, spec):
    raw = json.dumps([kind, spec], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()[:20]


@lru_cache(maxsize=1)
def manifest():
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {}


def estimated_ms(turns):
    """Speech length guess (150 wpm) for scripts whose file is missing."""
    words = sum(len(re.findall(r"\w+", text)) for _, text in turns)
    return int(words / 150 * 60_000)


class MediaStore:
    """Registers seed files as assets; remembers what is missing."""

    def __init__(self):
        self.assets = {
            a.meta["seed_key"]: a
            for a in Asset.objects.filter(meta__has_key="seed_key")
        }
        self.missing = []
        self.created = 0

    def get(self, kind, spec):
        key = media_key(kind, spec)
        row = manifest().get(key)
        if row is None or not (SEED_DIR / row["file"]).exists():
            self.missing.append((kind, key, spec))
            return None
        name = f"seed/{row['file']}"
        if not default_storage.exists(name):
            default_storage.save(
                name, ContentFile((SEED_DIR / row["file"]).read_bytes())
            )
        asset = self.assets.get(key)
        if asset is None:
            audio = kind == "audio"
            asset = Asset.objects.create(
                kind=Asset.Kind.AUDIO if audio else Asset.Kind.IMAGE,
                role=Asset.Role.STIMULUS_AUDIO if audio else Asset.Role.STIMULUS_IMAGE,
                file=name,
                content_type="audio/mpeg" if audio else "image/png",
                duration_ms=row.get("duration_ms"),
                width=row.get("width"),
                height=row.get("height"),
                sha256=row.get("sha256", ""),
                provider=row.get("provider", ""),
                model_name=row.get("model", ""),
                meta={"seed_key": key},
            )
            self.assets[key] = asset
            self.created += 1
        return asset


def render_image(spec):
    """Chart or map spec → (png bytes, width, height). Deterministic, no AI."""
    if spec.get("type") == "map":
        return _render_map(spec)
    from content.media.charts import render

    return render(spec)


def _render_map(spec):
    import io

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Ellipse

    fig, ax = plt.subplots(figsize=(9, 6), dpi=110)
    fig.subplots_adjust(0, 0, 1, 0.92)
    ax.set_xlim(0, 9)
    ax.set_ylim(6, 0)
    ax.set_facecolor("#e9f3e4")
    ax.set_xticks([])
    ax.set_yticks([])
    for path in spec["paths"]:
        xs, ys = [p[0] * 9 for p in path], [p[1] * 6 for p in path]
        ax.plot(xs, ys, color="#b8a888", lw=13, solid_capstyle="round", zorder=1)
        ax.plot(xs, ys, color="#f7efdc", lw=9, solid_capstyle="round", zorder=2)
    if spec.get("lake"):
        x, y, w, h = spec["lake"]
        ax.add_patch(
            Ellipse((x * 9, y * 6), w * 9, h * 6, fc="#a9d3ec", ec="#5b9bc0", zorder=3)
        )
    for text, x, y in spec["text"]:
        ax.text(
            x * 9,
            y * 6,
            text,
            ha="center",
            va="center",
            fontsize=12,
            zorder=5,
            fontweight="bold",
            color="#1e293b",
            bbox={"fc": "white", "ec": "none", "alpha": 0.85, "pad": 3},
        )
    for letter, (x, y) in spec["labels"].items():
        ax.add_patch(
            Circle((x * 9, y * 6), 0.24, fc="white", ec="#0a0d1f", lw=2, zorder=6)
        )
        ax.text(
            x * 9,
            y * 6,
            letter,
            ha="center",
            va="center",
            fontsize=14,
            zorder=7,
            fontweight="bold",
        )
    ax.annotate(
        "N",
        xy=(0.45, 0.3),
        xytext=(0.45, 0.95),
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        arrowprops={"arrowstyle": "-|>", "lw": 2, "color": "#0a0d1f"},
    )
    ax.set_title(spec["title"], fontsize=15, fontweight="bold")
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    width, height = fig.canvas.get_width_height()
    plt.close(fig)
    return buf.getvalue(), width, height
