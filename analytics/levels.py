"""Levels, stages and daily tasks.

- **Level** comes from XP. Every answer earns some, harder and better ones more, so
  steady work always moves it.
- **Stage** comes from ability. Each one has requirements (overall skill, no weak
  section, enough question types, mocks taken), so it can't be reached by repeating
  easy questions. A stage, once reached, is kept.
- **Daily tasks** are three small steps chosen from the student's own gaps.

Everything is calculated from stored answers, so it can be rebuilt at any time.
"""

from collections import defaultdict
from datetime import timedelta

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.urls import reverse
from django.utils import timezone

from attempts.models import Attempt, AttemptItem
from catalog.guide import qtype_guide
from catalog.models import PracticeMode, Section

from . import adaptive
from .models import DailyTask, LearnerProgress, SkillSnapshot, SkillState, XpEvent

LABELS = dict(Section.choices)
TASK_XP, ALL_TASKS_XP, MOCK_XP, STAGE_XP = 30, 40, 100, 200

# name, overall skill, weakest section, question types tried, mocks finished
STAGES = [
    ("Starter", 0, 0, 0, 0, "Everyone begins here. Find out where you stand."),
    ("Explorer", 30, 0, 4, 0, "You know the main question types."),
    ("Builder", 42, 30, 8, 0, "Your foundations hold in every skill."),
    ("Climber", 54, 42, 12, 1, "You can finish a full test and learn from it."),
    ("Challenger", 65, 54, 15, 2, "No weak skill is holding you back."),
    ("Expert", 76, 66, 18, 3, "Strong, steady results across the test."),
    ("Master", 86, 78, 20, 4, "Ready to perform at the top of the scale."),
]


# ------------------------------------------------------------------ levels


def level_from(xp):
    """Total XP → level and progress inside it. Level n needs 100 + 50(n−1) more."""
    level, need, rest = 1, 100, xp
    while rest >= need:
        rest -= need
        level += 1
        need += 50
    return {
        "level": level,
        "xp": xp,
        "into": rest,
        "need": need,
        "left": need - rest,
        "pct": round(100 * rest / need),
    }


def total_xp(user, exam):
    rows = XpEvent.objects.filter(user=user, exam=exam)
    return rows.aggregate(n=Sum("amount"))["n"] or 0


def item_xp(score, difficulty, times_before):
    """Points for one answered item; repeats of the same question earn less."""
    share = adaptive.item_share(score)
    if share is None or "unanswered" in (score.get("flags") or []):
        return 0
    size = min(3.0, 1 + float(score.get("max_raw") or 1) / 5)
    if score.get("traits"):
        size = 2.5  # written and spoken answers take longer
    worth = 8 * size * (0.35 + share) * (0.8 + 0.1 * difficulty)
    return round(worth * {0: 1, 1: 0.5}.get(times_before, 0.2))


def earn(user, exam, key, amount, label, day=None):
    XpEvent.objects.update_or_create(
        user=user,
        key=key,
        defaults={"exam": exam, "amount": amount, "label": label[:120]},
        create_defaults={
            "exam": exam,
            "amount": amount,
            "label": label[:120],
            "earned_on": day or timezone.localdate(),
        },
    )


# ------------------------------------------------------------------ stages


def _facts(user, exam):
    """The four numbers that stage requirements look at."""
    available = {
        str(s)
        for s in exam.question_types.filter(questions__is_active=True)
        .values_list("section", flat=True)
        .distinct()
    }
    by_section, types = defaultdict(list), 0
    for s in SkillState.objects.filter(user=user, exam=exam).select_related(
        "question_type"
    ):
        by_section[s.question_type.section].append((s.mastery, s.evidence))
        types += 1
    skills = {
        code: sum(m * e for m, e in rows) / sum(e for _, e in rows)
        for code, rows in by_section.items()
    }
    mocks = Attempt.objects.filter(
        user=user, exam=exam, mode=PracticeMode.FULL_MOCK, status=Attempt.Status.SCORED
    )
    # An abandoned mock doesn't count: at least half of it must be answered.
    finished = 0
    for a in mocks.prefetch_related("items"):
        items = list(a.items.all())
        blank = sum(
            "unanswered" in ((i.item_score or {}).get("flags") or []) for i in items
        )
        finished += bool(items) and blank <= len(items) / 2
    return {
        "skills": {c: skills.get(c) for c in sorted(available)},
        "overall": sum(skills.get(c, 0) for c in available) / max(len(available), 1),
        "lowest": min((skills.get(c, 0) for c in available), default=0),
        "types": types,
        "all_types": exam.question_types.filter(questions__is_active=True)
        .distinct()
        .count(),
        "mocks": finished,
    }


def requirements(index, facts, exam):
    """What stage `index` asks for, how far the student is, and where to go."""
    _, overall, lowest, types, mocks, _ = STAGES[index]
    types = min(types, facts["all_types"])
    smart = reverse("analytics:dashboard") + "#smart"
    rows = []

    def need(text, have, want, url, hint):
        if want:
            rows.append(
                {
                    "text": text,
                    "have": min(round(have), want) if have < want else round(have),
                    "want": want,
                    "met": have >= want,
                    "pct": min(100, round(100 * have / want)),
                    "url": url,
                    "hint": hint,
                }
            )

    need(
        f"Reach an overall skill of {overall}", facts["overall"], overall, smart,
        "Smart practice picks what moves this fastest.",
    )  # fmt: skip
    weak = min(facts["skills"], key=lambda c: facts["skills"][c] or 0, default="")
    need(
        f"Bring every skill to {lowest} (lowest: {LABELS.get(weak, '')})",
        facts["lowest"], lowest, smart,
        f"Choose {LABELS.get(weak, '')} in smart practice.",
    )  # fmt: skip
    need(
        f"Try {types} question types", facts["types"], types,
        reverse("catalog:exam_detail", args=[exam.slug]) + "?tab=types",
        "Open a type marked New.",
    )  # fmt: skip
    need(
        f"Finish {mocks} full mock{'s' if mocks != 1 else ''}", facts["mocks"], mocks,
        reverse("catalog:mock_list", args=[exam.slug]), "Answer at least half of it.",
    )  # fmt: skip
    return rows


def reached(facts, exam):
    stage = 0
    while stage + 1 < len(STAGES) and all(
        r["met"] for r in requirements(stage + 1, facts, exam)
    ):
        stage += 1
    return stage


def update_stage(user, exam, facts=None):
    facts = facts or _facts(user, exam)
    progress, _ = LearnerProgress.objects.get_or_create(user=user, exam=exam)
    now = reached(facts, exam)
    if now > progress.stage:
        for index in range(progress.stage + 1, now + 1):
            earn(
                user,
                exam,
                f"stage:{exam.pk}:{index}",
                STAGE_XP,
                f"Reached {STAGES[index][0]}",
            )
        progress.stage, progress.reached_at = now, timezone.now()
        progress.save()
    return progress, facts


# ------------------------------------------------------------------- tasks


def plan_day(user, exam, assigned=(), counts=None):
    """Create today's three tasks (once a day) → list of DailyTask.

    `assigned` are mocks from the client still to be done; `counts` are the
    question sets per skill the client allows in a session (0 = switched off).
    """
    day = timezone.localdate()
    rows = list(DailyTask.objects.filter(user=user, exam=exam, day=day))
    if rows:
        # A mock that was unassigned or deleted today is no longer a task.
        open_packs = {p.pk for p in assigned}
        gone = [
            t.pk
            for t in rows
            if t.kind == DailyTask.Kind.MOCK
            and not t.complete
            and t.pack_id not in open_packs
        ]
        DailyTask.objects.filter(pk__in=gone).delete()
        return [t for t in rows if t.pk not in gone]
    view = adaptive.overview(user, exam)
    sections = [s for s in view["sections"] if not counts or counts.get(s["code"])]
    if not sections:
        return []
    known = [s for s in sections if s["estimate"]]
    fresh = [s for s in sections if not s["estimate"]]
    focus = fresh[0] if fresh else min(known, key=lambda s: s["estimate"]["mastery"])
    amount = 4 if exam.kind == exam.Kind.PTE else 2
    if focus["code"] == "writing":
        amount = 1  # one essay is a day's work
    if counts:
        amount = min(amount, counts[focus["code"]])
    why = (
        "We have no result for this skill yet"
        if fresh
        else f"Your lowest skill right now ({focus['estimate']['mastery']}/100)"
    )
    tasks = [
        DailyTask(
            kind=DailyTask.Kind.SECTION, section=focus["code"], target=amount, why=why,
            title=f"Answer {amount} {focus['label']} question set" + "s" * (amount > 1),
        )
    ]  # fmt: skip
    types = [t for s in sections for t in s["types"]]
    due = sorted((t for t in types if t["due"]), key=lambda t: t["mastery"])
    today = set(
        AttemptItem.objects.filter(
            attempt__user=user, attempt__exam=exam, attempt__submitted_at__date=day
        ).values_list("question__question_type", flat=True)
    )
    new = [
        t
        for t in types
        if t["state"] is None
        and t["type"].section != focus["code"]
        and t["type"].pk not in today
    ]
    weak = sorted((t for t in types if t["state"]), key=lambda t: t["mastery"])
    choice, why = (
        (due[0], "Due for review, so you don't lose it") if due
        else (new[0], "New to you: more types, higher stage") if new
        else (weak[0], f"Your weakest type ({weak[0]['mastery']}/100)") if weak
        else (types[0], "A good place to start")
    )  # fmt: skip
    tasks.append(
        DailyTask(
            kind=DailyTask.Kind.TYPE, question_type=choice["type"], why=why,
            section=choice["type"].section, title=f"Practise {choice['type'].name}",
        )
    )  # fmt: skip
    if assigned:
        tasks.append(
            DailyTask(
                kind=DailyTask.Kind.MOCK, pack=assigned[0],
                title=f"Take {assigned[0].title}"[:200], why="Assigned to you",
            )
        )  # fmt: skip
    else:
        speaking = day.toordinal() % 2 == 0
        code = "speaking" if speaking else "writing"
        if any(s["code"] == code for s in sections):
            tasks.append(
                DailyTask(
                    kind=DailyTask.Kind.PRODUCE, section=code,
                    title="Record a spoken answer" if speaking else "Write one answer",
                    why="Speaking and Writing only improve when you produce language",
                )
            )  # fmt: skip
    for position, task in enumerate(tasks, start=1):
        task.user, task.exam, task.day, task.position = user, exam, day, position
    DailyTask.objects.bulk_create(tasks, ignore_conflicts=True)
    check_day(user, exam)
    return list(DailyTask.objects.filter(user=user, exam=exam, day=day))


def check_day(user, exam):
    """Count today's marked answers towards today's tasks and pay for finished ones."""
    day = timezone.localdate()
    tasks = list(DailyTask.objects.filter(user=user, exam=exam, day=day))
    if not tasks:
        return
    start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    answers = [
        row
        for row in AttemptItem.objects.filter(
            attempt__user=user, attempt__exam=exam, attempt__submitted_at__gte=start,
            attempt__status=Attempt.Status.SCORED,
        ).values(
            "section_code", "question__question_type", "item_score",
            "attempt__pack", "attempt__mode",
        )
        if "unanswered" not in ((row["item_score"] or {}).get("flags") or [])
    ]  # fmt: skip
    for task in tasks:
        if task.kind == DailyTask.Kind.TYPE:
            n = sum(
                r["question__question_type"] == task.question_type_id for r in answers
            )
        elif task.kind == DailyTask.Kind.MOCK:
            n = any(
                r["attempt__pack"] == task.pack_id
                and r["attempt__mode"] == PracticeMode.FULL_MOCK
                for r in answers
            )
        else:
            n = sum(r["section_code"] == task.section for r in answers)
        n = min(int(n), task.target)
        if n > task.done:
            task.done = n
            task.save(update_fields=["done"])
        if task.complete:
            earn(user, exam, f"task:{task.pk}", TASK_XP, task.title)
    if all(t.complete for t in tasks):
        earn(user, exam, f"day:{exam.pk}:{day}", ALL_TASKS_XP, "All daily tasks done")


def task_link(task):
    if task.kind == DailyTask.Kind.TYPE:
        args = [task.exam.slug, task.question_type.code]
        return reverse("catalog:qtype_list", args=args)
    if task.kind == DailyTask.Kind.MOCK:
        return reverse("catalog:mock_detail", args=[task.pack_id])
    return ""  # opens a smart session for the section


# ------------------------------------------------------------ after a test


def record_attempt(attempt):
    """Pay XP, check tasks and stages, and note what changed for the results page."""
    user, exam = attempt.user, attempt.exam
    key = f"attempt:{attempt.pk}"
    first_time = not XpEvent.objects.filter(user=user, key=key).exists()
    before = level_from(total_xp(user, exam))["level"]
    old = LearnerProgress.objects.filter(user=user, exam=exam).first()
    items = list(attempt.items.select_related("question"))
    seen = dict(
        AttemptItem.objects.filter(
            attempt__user=user,
            attempt__submitted_at__lt=attempt.submitted_at,
            question__in=[i.question_id for i in items],
            item_score__isnull=False,
        )
        .values("question")
        .annotate(n=Count("id"))
        .values_list("question", "n")
    )
    amount = sum(
        item_xp(i.item_score or {}, i.question.difficulty, seen.get(i.question_id, 0))
        for i in items
    )
    answered = sum(
        "unanswered" not in ((i.item_score or {}).get("flags") or []) for i in items
    )
    if attempt.mode == PracticeMode.FULL_MOCK and answered >= len(items) / 2:
        amount += MOCK_XP
    day = timezone.localtime(attempt.submitted_at).date()
    earn(
        user,
        exam,
        key,
        amount,
        attempt.pack.title if attempt.pack else attempt.get_mode_display(),
        day,
    )
    check_day(user, exam)
    progress, facts = update_stage(user, exam)
    SkillSnapshot.objects.update_or_create(
        user=user,
        exam=exam,
        day=day,
        defaults={
            "sections": {
                c: round(v) for c, v in facts["skills"].items() if v is not None
            }
        },
    )
    after = level_from(total_xp(user, exam))["level"]
    if first_time:
        stage_before = old.stage if old else 0
        attempt.meta["progress"] = {
            "xp": amount,
            "level": after,
            "level_up": after > before,
            "stage": STAGES[progress.stage][0],
            "stage_up": progress.stage > stage_before,
        }
        attempt.save(update_fields=["meta", "updated_at"])


# ----------------------------------------------------------------- display


def journey(user, exam):
    """Everything shown about a student's level, stage and next requirements."""
    progress, facts = update_stage(user, exam)
    level = level_from(total_xp(user, exam))
    last = progress.stage == len(STAGES) - 1
    path = [
        {
            "name": name,
            "about": about,
            "index": i,
            "state": "done"
            if i < progress.stage
            else "now"
            if i == progress.stage
            else "next"
            if i == progress.stage + 1
            else "later",
            "needs": requirements(i, facts, exam) if i > progress.stage else [],
            "score": adaptive.to_scale(exam, overall) if i > 1 else None,
        }
        for i, (name, overall, _, _, _, about) in enumerate(STAGES)
    ]
    needs = path[progress.stage + 1]["needs"] if not last else []
    return {
        **level,
        "stage": STAGES[progress.stage][0],
        "stage_index": progress.stage,
        "stage_count": len(STAGES),
        "about": STAGES[progress.stage][5],
        "next": None if last else path[progress.stage + 1],
        "needs": needs,
        "ready": round(sum(r["pct"] for r in needs) / len(needs)) if needs else 100,
        "path": path,
        "reached_at": progress.reached_at,
    }


def attach(members):
    """Add `.level` and `.stage` to a page of memberships in two queries."""
    ids = [m.user_id for m in members]
    exams = {m.user_id: m.user.profile.primary_exam_id for m in members}
    xp = defaultdict(int)
    for row in (
        XpEvent.objects.filter(user__in=ids)
        .values("user", "exam")
        .annotate(n=Sum("amount"))
    ):
        if row["exam"] == exams.get(row["user"]):
            xp[row["user"]] = row["n"]
    stages = {
        p.user_id: p.stage
        for p in LearnerProgress.objects.filter(user__in=ids)
        if p.exam_id == exams.get(p.user_id)
    }
    for m in members:
        m.level = level_from(xp[m.user_id])["level"]
        m.stage = STAGES[stages.get(m.user_id, 0)][0]


def xp_by_day(user, exam, days=14):
    start = timezone.localdate() - timedelta(days=days - 1)
    rows = dict(
        XpEvent.objects.filter(user=user, exam=exam, earned_on__gte=start)
        .values("earned_on")
        .annotate(n=Sum("amount"))
        .values_list("earned_on", "n")
    )
    return [
        {"day": start + timedelta(days=i), "n": rows.get(start + timedelta(days=i), 0)}
        for i in range(days)
    ]


def learning_graph(user, exam, limit=60):
    """Chart data: skill per section by study day, with the student's goal."""
    snaps = list(
        SkillSnapshot.objects.filter(user=user, exam=exam).order_by("-day")[:limit]
    )
    snaps.reverse()
    codes = [c for c, _ in Section.choices if any(c in s.sections for s in snaps)]
    values = [v for s in snaps for v in s.sections.values()] or [0, 100]
    return {
        "labels": [s.day.strftime("%d %b").lstrip("0") for s in snaps],
        "lines": [
            {
                "label": LABELS[c],
                "code": c,
                "values": [s.sections.get(c) for s in snaps],
            }
            for c in codes
        ],
        "min": max(0, (min(values) - 10) // 10 * 10),
        "max": min(100, (max(values) + 19) // 10 * 10),
        "count": len(snaps),
    }


def suggestions(user, exam, overview, limit=3):
    """Specific advice: weakest types with their technique, then repeated mistakes."""
    out = []
    types = [t for s in overview["sections"] for t in s["types"] if t["state"]]
    for t in sorted(types, key=lambda t: t["mastery"])[:2]:
        if t["mastery"] >= overview["goal"]:
            continue
        guide = qtype_guide(t["type"].code)
        out.append(
            {
                "title": f"{t['type'].name}: {t['mastery']} of {overview['goal']}",
                "text": guide["tip"] if guide else "Practise this type next.",
                "url": reverse("catalog:qtype_list", args=[exam.slug, t["type"].code]),
                "cta": "Practise",
            }
        )
    counts, example = defaultdict(int), {}
    items = AttemptItem.objects.filter(
        attempt__user=user, attempt__exam=exam, item_score__isnull=False,
        section_code__in=["writing", "speaking"],
    ).order_by("-id")[:20]  # fmt: skip
    for item in items:
        for note in item.item_score.get("feedback") or []:
            if not note["good"]:
                counts[note["trait"]] += 1
                example.setdefault(note["trait"], (note["text"], item))
    if counts:
        trait = max(counts, key=counts.get)
        text, item = example[trait]
        out.append(
            {
                "title": trait.replace("_", " ").capitalize()
                if trait.islower()
                else trait,
                "text": text,
                "url": reverse("attempts:review", args=[item.attempt_id]),
                "cta": "See the feedback",
            }
        )
    return out[:limit]


def milestones(user, exam, facts_view, streak):
    """Small achievements, always calculated from real results."""
    done = Attempt.objects.filter(user=user, exam=exam, status=Attempt.Status.SCORED)
    answers = facts_view["answers"]
    strong = sum(
        1
        for s in facts_view["sections"]
        for t in s["types"]
        if (t["mastery"] or 0) >= 78
    )
    days = done.annotate(d=TruncDate("submitted_at")).values("d").distinct().count()
    rows = [
        ("First step", "Finish your first session", done.count(), 1),
        ("Full test", "Finish a full mock", done.filter(mode="full_mock").count(), 1),
        ("Regular", "Study on 7 different days", days, 7),
        ("On a roll", "Reach a 7-day streak", streak, 7),
        ("Century", "Have 100 answers marked", answers, 100),
        ("Specialist", "Get 5 question types to Strong", strong, 5),
    ]
    return [
        {"name": n, "text": t, "have": min(h, w), "want": w, "met": h >= w}
        for n, t, h, w in rows
    ]


def rebuild(user, exam):
    """Recalculate XP, stage and graph from stored answers (for older results)."""
    for attempt in Attempt.objects.filter(
        user=user, exam=exam, status=Attempt.Status.SCORED, submitted_at__isnull=False
    ).order_by("submitted_at"):
        if not XpEvent.objects.filter(user=user, key=f"attempt:{attempt.pk}").exists():
            record_attempt(attempt)
