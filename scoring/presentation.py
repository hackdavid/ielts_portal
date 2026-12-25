"""Template view models for results and answer review."""

from django.urls import reverse

from catalog.models import Section

from .engines import deterministic
from .services import SECTION_ORDER

LABELS = dict(Section.choices)


def overall_text(breakdown):
    if breakdown is None or breakdown.overall is None:
        return ""
    if breakdown.scale == breakdown.Scale.IELTS_BAND:
        return f"{breakdown.overall:.1f}"
    return f"{breakdown.overall:.0f}"


def section_rows(breakdown):
    rows = []
    sections = breakdown.sections or {}
    ielts = breakdown.scale == breakdown.Scale.IELTS_BAND
    for code in SECTION_ORDER:
        data = sections.get(code)
        if not data:
            continue
        if ielts:
            value = f"{data['band']:.1f}"
            detail = (
                f"{data['raw']:g} / {data['max_raw']:g} correct"
                if "raw" in data
                else "Practice estimate from criteria"
            )
            if "raw_out_of_40" in data:
                detail += f" (≈ {data['raw_out_of_40']}/40)"
        else:
            value = str(data["score"])
            detail = f"{data['percent']:g}% of available marks"
        rows.append(
            {"code": code, "label": LABELS[code], "value": value, "detail": detail}
        )
    return rows


def _criteria(code):
    from .defaults import IELTS

    return IELTS.get(f"{code}_traits", [])


def trait_rows(breakdown):
    return [
        {
            "section": LABELS.get(code, code),
            "traits": traits,
            "missing": sorted(set(_criteria(code)) - set(traits)),
        }
        for code, traits in (breakdown.traits or {}).items()
    ]


def question_preview(question):
    """A bank question as the player shows it, plus its key, for client staff."""
    from types import SimpleNamespace

    from attempts.rendering import build_all
    from attempts.services import media_refs

    stem = {
        **question.stem,
        "_engine": question.question_type.engine,
        "_qtype": question.question_type.name,
        **media_refs(question),
    }
    item = SimpleNamespace(
        stem_snapshot=stem, response={}, response_flags={}, order=1,
        time_limit_sec=None, audio_id=None,
    )  # fmt: skip
    key, meta = question.answer_key or {}, question.scorer_meta or {}
    result = deterministic(question.question_type.engine, stem, key, {}, {})
    answers = [
        {"label": d["label"], "expected": d["expected"]}
        for d in result.get("details") or []
        if d.get("expected") not in ("", "—", None)
    ]
    if key.get("spoken"):
        answers = [{"label": "Answer", "expected": " / ".join(key["spoken"])}]
    return {
        "view": build_all([item])[0],
        "answers": answers,
        "transcript": meta.get("transcript"),
        "points": [p.split("|")[0] for p in meta.get("key_points") or []],
    }


def practice_summary(attempt):
    """Marks for short practice, where an exam score would be misleading."""
    from catalog.models import PracticeMode

    if attempt.mode not in (PracticeMode.QUESTION, PracticeMode.ADAPTIVE):
        return None
    from analytics.adaptive import item_share

    rows = []
    for item in attempt.items.select_related("question__question_type"):
        share = item_share(item.item_score)
        rows.append(
            {
                "name": item.question.question_type.name,
                "percent": None if share is None else round(share * 100),
                "reason": (attempt.meta.get("reasons") or {}).get(str(item.order)),
            }
        )
    marked = [r["percent"] for r in rows if r["percent"] is not None]
    return {
        "rows": rows,
        "percent": round(sum(marked) / len(marked)) if marked else None,
    }


def priorities(attempt, limit=4):
    """The most common things to improve across Writing and Speaking answers."""
    seen, out = set(), []
    for item in attempt.items.all():
        for note in (item.item_score or {}).get("feedback") or []:
            if not note["good"] and note["trait"] not in seen:
                seen.add(note["trait"])
                out.append({**note, "order": item.order})
    return out[:limit]


def review_items(attempt, recording_url="attempts:recording"):
    from attempts.rendering import build_all

    out = []
    items = list(attempt.items.select_related("question__question_type", "question"))
    for item, view in zip(items, build_all(items)):
        score = item.item_score or {}
        stem = item.stem_snapshot or {}
        meta = (item.answer_key_snapshot or {}).get("_meta")
        if meta is None:
            meta = item.question.scorer_meta or {}
        recording = (
            reverse(recording_url, args=[attempt.pk, item.order])
            if item.audio_id
            else None
        )
        out.append(
            {
                "order": item.order,
                "key": str(item.order),
                "section": LABELS.get(item.section_code, item.section_code),
                "qtype": stem.get("_qtype", item.question.question_type.name),
                "title": item.question.title,
                "prompt": stem.get("prompt") or stem.get("instructions"),
                "score": score,
                "details": score.get("details") or [],
                "traits": score.get("traits") or {},
                "flags": score.get("flags") or [],
                "transcript": meta.get("transcript"),
                "text": (item.response or {}).get("text")
                if score.get("words") is not None
                else None,
                "recording": recording,
                "audio": view["audio"],
                "image": view["image"],
                "passage": stem.get("passage"),
                "reference": meta.get("reference_text"),
                "feedback": score.get("feedback") or [],
                "metrics": score.get("metrics") or {},
                "not_assessed": score.get("not_assessed") or [],
                "said": score.get("transcript"),
                "excluded": score.get("excluded"),
                "reason": (attempt.meta.get("reasons") or {}).get(str(item.order)),
            }
        )
    return out
