"""Score submitted attempts: item scores → section scores → ScoreBreakdown."""

import logging
import traceback

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from attempts.models import Attempt, AttemptItem
from catalog.models import Exam, PracticeMode, Section

from . import engines, productive, speech
from .defaults import DEFAULT_VERSION, defaults_for
from .models import ScoreBreakdown, ScoringConfig

log = logging.getLogger(__name__)
SCORER_VERSIONS = {"det": "2", "rules": "1"}
SECTION_LABELS = dict(Section.choices)
SECTION_ORDER = ["listening", "reading", "writing", "speaking"]
SCORABLE = {Attempt.Status.SUBMITTED, Attempt.Status.SCORING, Attempt.Status.FAILED}


def ensure_default_configs():
    created = 0
    for exam in Exam.objects.all():
        if not exam.scoring_configs.filter(tenant=None).exists():
            ScoringConfig.objects.create(
                exam=exam,
                version=DEFAULT_VERSION,
                is_active=True,
                weights=defaults_for(exam),
            )
            created += 1
    return created


def get_config(exam, tenant=None):
    """Return (version, weights) — tenant config, else platform, else built-in."""
    configs = exam.scoring_configs.filter(is_active=True).order_by("-created_at")
    config = (tenant and configs.filter(tenant=tenant).first()) or configs.filter(
        tenant=None
    ).first()
    weights = defaults_for(exam)
    if config is None:
        return f"{DEFAULT_VERSION}-builtin", weights
    weights.update(config.weights or {})
    return config.version, weights


def voice_metrics(item):
    """Voice measurements for a recording; analysed once, then reused."""
    if not item.audio_id:
        return None
    saved = (item.audio.meta or {}).get("voice")
    if saved:
        return saved
    try:
        with item.audio.file.open("rb") as fh:
            metrics = speech.analyse(fh.read())
    except (OSError, ValueError):
        return {"ok": False, "reason": "unreadable"}
    item.audio.meta = {**(item.audio.meta or {}), "voice": metrics}
    item.audio.save(update_fields=["meta"])
    return metrics


def score_item(item, cfg, ielts):
    stem = item.stem_snapshot or {}
    engine = stem.get("_engine", "")
    snapshot = item.answer_key_snapshot or {}
    meta = snapshot.get("_meta") or {}
    key = {k: v for k, v in snapshot.items() if k != "_meta"}
    response = item.response if isinstance(item.response, dict) else {}
    if engine == engines.E.WRITING_TEXT:
        text = str(response.get("text") or "")
        result = productive.score_writing(stem, meta, text, cfg, ielts)
    elif engine == engines.E.SPEAKING_AUDIO:
        spoken = productive.clean_transcript(response.get("transcript"))
        metrics = voice_metrics(item)
        result = productive.score_speaking(stem, meta, key, metrics, spoken, cfg, ielts)
    else:
        result = engines.deterministic(engine, stem, key, response, cfg)
    if not _answered(item):
        result.setdefault("flags", []).append("unanswered")
    item.item_score = result
    item.score_status = (
        item.ScoreStatus.SKIPPED if result.get("excluded") else item.ScoreStatus.SCORED
    )
    return result


def _answered(item):
    from attempts.services import has_answer

    return bool(item.audio_id) or has_answer(item.response)


def _band_lookup(table, raw):
    for minimum, band in table:
        if raw >= minimum:
            return float(band)
    return 0.0


def round_overall(x):
    """IELTS-style: .25 rounds up to .5 and .75 up to the next whole band."""
    return int(x * 2 + 0.5) / 2


def _weighted(values):
    total = sum(w for _, w in values)
    return sum(v * w for v, w in values) / total if total else 0.0


def _ielts_rollup(items, cfg, full=True):
    sections, traits = {}, {}
    items = [i for i in items if not i.item_score.get("excluded")]
    for code in SECTION_ORDER:
        rows = [i for i in items if i.section_code == code]
        if not rows:
            continue
        if code in ("listening", "reading"):
            raw = sum(i.item_score["raw"] for i in rows)
            max_raw = sum(i.item_score["max_raw"] for i in rows)
            total = cfg["band_raw_total"]
            scaled = round(raw * total / max_raw) if max_raw else 0
            band = _band_lookup(cfg["band_tables"][code], scaled)
            sections[code] = {
                "band": band,
                "raw": raw,
                "max_raw": max_raw,
                "percent": round(100 * raw / max_raw, 1) if max_raw else 0.0,
            }
            if max_raw != total:
                sections[code]["raw_out_of_40"] = scaled
            continue
        weights = cfg.get("writing_task_weights", {}) if code == "writing" else {}
        values = [
            (i.item_score["band"], weights.get(i.question.question_type.code, 1))
            for i in rows
        ]
        sections[code] = {"band": engines.snap_half(_weighted(values))}
        names = cfg[f"{code}_traits"]
        traits[code] = {}
        for n in names:
            marks = [
                i.item_score["traits"][n] for i in rows if n in i.item_score["traits"]
            ]
            if marks:
                traits[code][n] = round(sum(marks) / len(marks), 1)
    bands = [s["band"] for s in sections.values()]
    overall = round_overall(sum(bands) / len(bands)) if bands else None
    return overall, sections, None, traits or None


def pte_display(x, scale):
    value = round(scale["offset"] + scale["factor"] * x)
    return max(scale["min"], min(scale["max"], value))


def _pte_rollup(items, cfg, full=True):
    scale = cfg["pte_scale"]
    item_weights = cfg.get("item_weights", {})
    items = [
        i for i in items if i.item_score["max_raw"] and not i.item_score.get("excluded")
    ]
    skill_map = cfg.get("skill_map", {}) if full else {}
    pools = {code: [] for code in SECTION_ORDER}
    for item in items:
        code = item.question.question_type.code
        value = (item.item_score["scaled"], item_weights.get(code, 1))
        for skill in skill_map.get(code) or [item.section_code]:
            pools[skill].append(value)
    sections, raw_means = {}, []
    for code, values in pools.items():
        if not values:
            continue
        mean = _weighted(values)
        sections[code] = {"score": pte_display(mean, scale), "percent": round(mean, 1)}
        raw_means.append((mean, cfg["section_weights"].get(code, 1)))
    overall = pte_display(_weighted(raw_means), scale) if raw_means else None
    enabling = {}
    for label, names in cfg["enabling"].items():
        values = [
            i.item_score["traits"][n]
            for i in items
            for n in names
            if n in (i.item_score.get("traits") or {})
        ]
        if values:
            enabling[label] = pte_display(20 * sum(values) / len(values), scale)
    return overall, sections, enabling or None, None


def _summary(item):
    score = item.item_score
    return {
        "order": item.order,
        "section": item.section_code,
        "qtype": item.question.question_type.code,
        "raw": score["raw"],
        "max_raw": score["max_raw"],
        "scaled": score["scaled"],
        "band": score.get("band"),
        "scorer": score["scorer"],
        "excluded": bool(score.get("excluded")),
    }


def score_attempt(attempt, *, force=False):
    """Mark every item and save the ScoreBreakdown. Safe to call repeatedly."""
    with transaction.atomic():
        locked = Attempt.objects.select_for_update().get(pk=attempt.pk)
        allowed = SCORABLE | ({Attempt.Status.SCORED} if force else set())
        if locked.status not in allowed:
            return locked
        locked.status = Attempt.Status.SCORING
        locked.save(update_fields=["status", "updated_at"])
    try:
        with transaction.atomic():
            _score(locked)
    except Exception as exc:  # noqa: BLE001 — any scorer failure marks FAILED
        log.exception("Scoring failed for attempt %s", locked.pk)
        locked.status = Attempt.Status.FAILED
        locked.meta = {
            **locked.meta,
            "scoring_error": repr(exc),
            "scoring_trace": traceback.format_exc()[-2000:],
        }
        locked.save(update_fields=["status", "meta", "updated_at"])
    return locked


def _score(attempt):
    ielts = attempt.exam.kind == Exam.Kind.IELTS
    version, cfg = get_config(attempt.exam, attempt.tenant)
    items = list(attempt.items.select_related("question__question_type", "audio"))
    for item in items:
        score_item(item, cfg, ielts)
    AttemptItem.objects.bulk_update(items, ["item_score", "score_status"])
    rollup = _ielts_rollup if ielts else _pte_rollup
    full = attempt.mode == PracticeMode.FULL_MOCK
    overall, sections, enabling, traits = rollup(items, cfg, full)
    if attempt.mode in (PracticeMode.QUESTION, PracticeMode.ADAPTIVE):
        overall = None  # a few questions are not enough for an exam score
    ScoreBreakdown.objects.update_or_create(
        attempt=attempt,
        defaults={
            "overall": overall,
            "scale": cfg["scale"],
            "sections": sections,
            "enabling": enabling,
            "traits": traits,
            "items_summary": [_summary(i) for i in items],
            "config_version": version,
            "scorer_versions": SCORER_VERSIONS,
            "disclaimer": settings.PRACTICE_SCORE_DISCLAIMER,
        },
    )
    attempt.status = Attempt.Status.SCORED
    attempt.scored_at = timezone.now()
    attempt.meta = {
        k: v for k, v in attempt.meta.items() if not k.startswith("scoring_")
    }
    attempt.save(update_fields=["status", "scored_at", "meta", "updated_at"])
    from analytics.adaptive import rebuild_skills
    from analytics.levels import record_attempt

    rebuild_skills(attempt.user, attempt.exam)
    record_attempt(attempt)
