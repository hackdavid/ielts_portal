"""Personalised practice: skill estimates and question selection.

1. `rebuild_skills` replays a student's scored answers in order. Each answer
   moves the estimate for its question type towards the result, by more when the
   result is surprising for that difficulty and when little is known yet.
2. `build_session` ranks question types (weak, unseen, due for review), then
   picks questions the student has not seen, at a difficulty they should get
   right about `target_success` percent of the time.

All arithmetic, no external service, so the same history gives the same plan.
"""

import math
from collections import defaultdict
from datetime import timedelta

from django.db.models import Count
from django.utils import timezone

from attempts.models import AttemptItem, QuestionExposure
from catalog.models import (
    MockPackItem,
    PortalSettings,
    Question,
    QuestionType,
    Section,
)

from .models import SkillState

START = 45.0
SPREAD = 14.0
HISTORY = 600
GOOD = 0.75
REVIEW_DAYS = [1, 3, 7, 14, 30]
LABELS = dict(Section.choices)
E = QuestionType.Engine


def difficulty_points(level):
    """Question level 1–5 → position on the 0–100 mastery scale."""
    return 20 + (level - 1) * 15


def expected_score(mastery, level):
    return 1 / (1 + math.exp(-(mastery - difficulty_points(level)) / SPREAD))


def item_share(score):
    """0–1 result of an item, or None when it was not marked."""
    if not score or score.get("excluded"):
        return None
    if score.get("band") is not None:
        return min(1.0, float(score["band"]) / 9)
    if not score.get("max_raw"):
        return None
    return max(0.0, min(1.0, float(score["raw"]) / float(score["max_raw"])))


def rebuild_skills(user, exam):
    rows = list(
        AttemptItem.objects.filter(
            attempt__user=user,
            attempt__exam=exam,
            attempt__submitted_at__isnull=False,
            item_score__isnull=False,
        )
        .order_by("-attempt__submitted_at", "-order")
        .values_list(
            "question__question_type_id",
            "question__difficulty",
            "item_score",
            "attempt__submitted_at",
            "attempt_id",
            "section_code",
        )[:HISTORY]
    )
    rows.reverse()
    # A section left completely blank says nothing about ability.
    touched = {
        (attempt, section)
        for _, _, score, _, attempt, section in rows
        if "unanswered" not in (score.get("flags") or [])
    }
    states = {}
    for qtype_id, level, score, when, attempt, section in rows:
        share = item_share(score)
        if share is None or (attempt, section) not in touched:
            continue
        s = states.setdefault(
            qtype_id,
            SkillState(user=user, exam=exam, question_type_id=qtype_id, mastery=START),
        )
        weight = min(1.5, 0.7 + 0.08 * float(score.get("max_raw") or 1))
        if score.get("band") is not None or score.get("traits"):
            # Extended answers are judged directly, not as a chance of being right.
            target, step = share * 100, 0.55 / (1 + s.evidence / 4) + 0.15
            s.mastery += step * (target - s.mastery)
        else:
            step = (26 / (1 + s.evidence / 4) + 6) * weight
            s.mastery += step * (share - expected_score(s.mastery, level))
        s.mastery = max(2.0, min(98.0, s.mastery))
        s.evidence += weight
        s.answers += 1
        s.streak = s.streak + 1 if share >= GOOD else 0
        s.last_score, s.last_practised_at = share, when
        wait = REVIEW_DAYS[min(s.streak, len(REVIEW_DAYS) - 1)]
        s.due_at = when + timedelta(days=wait)
    fields = [
        "mastery", "evidence", "answers", "streak", "last_score", "last_practised_at",
        "due_at",
    ]  # fmt: skip
    SkillState.objects.bulk_create(
        states.values(),
        update_conflicts=True,
        unique_fields=["user", "question_type"],
        update_fields=fields,
    )
    SkillState.objects.filter(user=user, exam=exam).exclude(
        question_type_id__in=states
    ).delete()
    return states


# ------------------------------------------------------------- estimates


def to_scale(exam, mastery):
    """Mastery → exam score (band in halves, or PTE 10–90)."""
    if exam.kind == exam.Kind.IELTS:
        return max(1.0, min(9.0, int(mastery / 100 * 9 * 2 + 0.5) / 2))
    return round(10 + 0.8 * mastery)


def target_mastery(exam, target):
    if target is None:
        return 75.0
    if exam.kind == exam.Kind.IELTS:
        return max(20.0, min(98.0, float(target) / 9 * 100))
    return max(20.0, min(98.0, (float(target) - 10) / 0.8))


def type_weights(exam):
    """How much of the real test each question type is, from the full mock."""
    rows = (
        MockPackItem.objects.filter(
            pack__exam=exam, pack__is_active=True, pack__tenant=None
        )
        .values("question__question_type")
        .annotate(n=Count("id"))
        .values_list("question__question_type", "n")
    )
    counts = dict(rows)
    top = max(counts.values(), default=1)
    return {k: v / top for k, v in counts.items()}


def overview(user, exam, target=None):
    """Everything the dashboard and institute pages show about a student."""
    states = {
        s.question_type_id: s
        for s in SkillState.objects.filter(user=user, exam=exam).select_related(
            "question_type"
        )
    }
    qtypes = list(
        exam.question_types.filter(questions__is_active=True).distinct().order_by("pk")
    )
    goal = target_mastery(exam, target)
    now = timezone.now()
    sections = defaultdict(list)
    for qt in qtypes:
        s = states.get(qt.pk)
        sections[qt.section].append(
            {
                "type": qt,
                "state": s,
                "mastery": round(s.mastery) if s else None,
                "level": level_name(s.mastery if s else None),
                "due": bool(s and s.due_at and s.due_at <= now),
                "sure": bool(s and s.evidence >= 4),
            }
        )
    out, estimates = [], []
    for code, rows in sections.items():
        known = [r for r in rows if r["state"]]
        estimate = None
        if known:
            total = sum(r["state"].evidence for r in known)
            mastery = (
                sum(r["state"].mastery * r["state"].evidence for r in known) / total
            )
            estimate = {
                "mastery": round(mastery),
                "score": to_scale(exam, mastery),
                "answers": sum(r["state"].answers for r in known),
            }
            estimates.append(mastery)
        out.append(
            {"code": code, "label": LABELS[code], "types": rows, "estimate": estimate}
        )
    whole = len(estimates) == len(sections) and estimates
    mean = sum(estimates) / len(estimates) if estimates else None
    return {
        "sections": out,
        "goal": round(goal),
        "goal_score": target,
        "answers": sum(s.answers for s in states.values()),
        "estimate": to_scale(exam, mean) if whole else None,
        "missing_sections": [s["label"] for s in out if not s["estimate"]],
        "on_track": bool(whole and mean >= goal - 3),
        "due_count": sum(1 for s in out for r in s["types"] if r["due"]),
    }


def level_name(mastery):
    if mastery is None:
        return "New"
    if mastery < 40:
        return "Needs work"
    if mastery < 60:
        return "Developing"
    if mastery < 78:
        return "Good"
    return "Strong"


# ------------------------------------------------------------- selection


def question_seconds(question):
    """Comfortable time for one question set in practice."""
    qtype, stem = question.question_type, question.stem or {}
    if qtype.engine == E.SPEAKING_AUDIO:
        talk = stem.get("talk_sec") or stem.get("record_sec")
        talk = talk or 30 * max(2, len(stem.get("questions") or []))
        audio = (question.audio.duration_ms or 0) // 1000 if question.audio_id else 0
        return int((stem.get("prep_sec") or 0) + talk + audio + 25)
    if qtype.engine == E.WRITING_TEXT:
        return qtype.default_time_sec or 1200
    parts = (
        len(stem.get("items") or [])
        or len(stem.get("statements") or [])
        or len(stem.get("blanks") or [])
        or str(stem.get("text", "")).count("{")
        or 1
    )
    seconds = 30 * parts + 30
    if question.audio_id:
        seconds += (
            (question.audio.duration_ms or 0)
            // 1000
            * (2 if qtype.exam.kind == "ielts" else 1)
        )
    passage = stem.get("passage") or stem.get("text") or ""
    if not passage and question.stimulus_id:
        passage = question.stimulus.body
    seconds += len(passage.split()) * 60 // 170
    return max(45, min(1200, seconds))


def wanted_level(mastery, success):
    """Question level whose expected score is closest to the target success rate."""
    p = min(0.95, max(0.5, success / 100))
    points = mastery - SPREAD * math.log(p / (1 - p))
    return max(1, min(5, round((points - 20) / 15 + 1)))


def build_session(
    user, exam, questions, *, minutes=None, section=None, target=None, counts=None
):
    """Choose practice questions → [{question, seconds, reason}] in exam order.

    `questions` is the queryset the student is allowed to see. With `counts`
    ({section: number of question sets}, set by the client) those numbers decide
    the length instead of the time.
    """
    settings = PortalSettings.load()
    budget = 60 * (minutes or settings.smart_minutes)
    pool = questions.filter(exam=exam, pool__in=Question.PRACTICE_POOLS, is_active=True)
    if section:
        pool = pool.filter(question_type__section=section)
        counts = {section: counts.get(section, 0)} if counts else None
    by_type = defaultdict(list)
    for q in pool.select_related("question_type__exam", "audio", "stimulus"):
        by_type[q.question_type].append(q)
    if not by_type:
        return []
    states = {
        s.question_type_id: s for s in SkillState.objects.filter(user=user, exam=exam)
    }
    seen = dict(
        QuestionExposure.objects.filter(user=user, question__exam=exam).values_list(
            "question_id", "last_seen_at"
        )
    )
    weights, goal, now = (
        type_weights(exam),
        target_mastery(exam, target),
        timezone.now(),
    )

    def priority(qt):
        s = states.get(qt.pk)
        importance = 0.7 + 0.6 * weights.get(qt.pk, 0.3)
        if s is None:
            return 0.55 * importance
        gap = max(0.0, goal - s.mastery) / 100
        due = 0.2 if s.due_at and s.due_at <= now else 0.0
        rested = now - s.last_practised_at > timedelta(hours=6)
        unsure = 0.25 / (1 + s.evidence)
        return (1.1 * gap + due + unsure + (0.08 if rested else 0)) * importance

    ranks = {qt: priority(qt) for qt in by_type}
    limit = budget if section else budget * 0.5
    spent, per_section, chosen = 0, defaultdict(int), []
    picked = defaultdict(int)
    while ranks:
        qt = max(ranks, key=lambda t: (ranks[t], -t.pk))
        s = states.get(qt.pk)
        level = wanted_level(s.mastery if s else START, settings.target_success)
        options = [
            (q.pk in seen, seen.get(q.pk) or now, abs(q.difficulty - level), q.title, q)
            for q in by_type[qt]
            if all(q.pk != c["question"].pk for c in chosen)
        ]
        # Unseen first (closest level), then the one seen longest ago.
        fresh = sorted((o for o in options if not o[0]), key=lambda o: o[2:4])
        old = sorted((o for o in options if o[0]), key=lambda o: (o[1], o[2], o[3]))
        placed = False
        for *_, q in fresh + old:
            seconds = question_seconds(q)
            if counts:
                if picked[qt.section] >= counts.get(qt.section, 0):
                    continue
            elif spent + seconds > budget * 1.1:
                continue
            elif per_section[qt.section] and per_section[qt.section] + seconds > limit:
                continue
            chosen.append(
                {"question": q, "seconds": seconds, "reason": _reason(s, q, goal, now)}
            )
            spent += seconds
            picked[qt.section] += 1
            per_section[qt.section] += seconds
            placed = True
            break
        ranks[qt] *= 0.45
        same = sum(c["question"].question_type == qt for c in chosen)
        if not placed or (same >= 3 and not counts):
            del ranks[qt]
        if not counts and spent >= budget * 0.95:
            break
    from catalog.demo import SECTION_ORDER

    order = [str(c) for c in SECTION_ORDER.get(exam.kind, Section.values)]
    chosen.sort(
        key=lambda c: (
            order.index(c["question"].question_type.section),
            c["question"].question_type_id,
            c["question"].difficulty,
        )
    )
    return chosen


def _reason(state, question, goal, now):
    if state is None:
        return "New to you: we need an answer to place your level"
    if state.last_score < 0.5:
        return f"You scored {round(state.last_score * 100)}% last time"
    if state.mastery < goal - 8:
        return f"Below your target (skill {round(state.mastery)}, goal {round(goal)})"
    if state.due_at and state.due_at <= now:
        return "Due for review so you don't lose it"
    if question.difficulty >= 4:
        return "A harder one to stretch you"
    return "Keeps a strong skill warm"


def focus_types(user, exam, target=None, limit=3):
    """Weakest question types with evidence, for the dashboard card."""
    goal = target_mastery(exam, target)
    rows = (
        SkillState.objects.filter(user=user, exam=exam)
        .select_related("question_type")
        .order_by("mastery")[:limit]
    )
    return [
        {
            "type": s.question_type,
            "mastery": round(s.mastery),
            "gap": round(goal - s.mastery),
        }
        for s in rows
    ]
