"""A small demo class with three weeks of answers, so local dashboards have data.

The answers are invented; the marks come from the real scoring code.
"""

import random
from datetime import timedelta
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.utils import timezone

from accounts.services import get_profile
from analytics import adaptive
from attempts.models import Attempt
from attempts.services import start_adaptive, start_pack
from catalog.models import Exam, MockPack, Question
from scoring.engines import _key_map
from scoring.services import _score
from tenancy.services import join

from .services import assign

# username, name, chance of a right answer at the start, sessions, days since the last
CLASS = [
    ("anjali", "Anjali Shrestha", 0.72, 9, 0),
    ("prakash", "Prakash Adhikari", 0.55, 7, 1),
    ("sunita", "Sunita Tamang", 0.45, 8, 0),
    ("dipesh", "Dipesh Rai", 0.35, 4, 9),
    ("mina", "Mina Magar", 0.5, 0, None),
]
TEXT = (
    "Many people move from villages to cities to find work or to study. In my "
    "opinion, this change brings both benefits and problems. On the one hand, a city "
    "offers better jobs, hospitals and colleges. For example, a student from a small "
    "hill town can meet experienced teachers and use a good library. As a result, "
    "families can earn more and plan for the future. On the other hand, cities grow "
    "too fast, so rents rise and the air becomes dirty. Villages also lose young "
    "workers, and older people are left without help on their farms. Governments "
    "should therefore invest in roads, internet and small businesses outside the "
    "capital. If good services were available closer to home, fewer people would "
    "feel that they have to leave. "
)


def respond(item, chance, rng):
    """An answer that is right with probability `chance` for each question."""
    engine, key = item.stem_snapshot["_engine"], item.answer_key_snapshot
    if engine == "writing_text":
        return {"text": TEXT * (2 if chance > 0.5 else 1)}
    if engine == "speaking_audio":
        return {}
    if isinstance(key.get("correct"), list):
        right = rng.random() < chance
        return {"answer": key["correct"] if right else key["correct"][:1]}
    out = {}
    for name, value in (_key_map(key) or {}).items():
        value = value[0] if isinstance(value, list) else value
        out[name] = value if rng.random() < chance else "not sure"
    return out


def finish(attempt, when, chance, rng):
    items = list(attempt.items.all())
    for item in items:
        item.response = respond(item, chance, rng)
    type(items[0]).objects.bulk_update(items, ["response"])
    attempt.started_at = when - timedelta(minutes=25)
    attempt.submitted_at = when
    attempt.status = Attempt.Status.SUBMITTED
    attempt.save()
    _score(attempt)


def build(tenant, teacher):
    """Create the class once; later runs change nothing."""
    User = get_user_model()
    if User.objects.filter(username=CLASS[0][0]).exists():
        return 0
    exam = Exam.objects.get(code="IELTS_ACADEMIC")
    pack = MockPack.objects.get(exam=exam, tenant=None, is_free=True)
    now, users = timezone.now(), {}
    for username, name, chance, sessions, last in CLASS:
        rng = random.Random(username)
        user = User(username=username, email=f"{username}@example.com")
        user.set_password(f"{username}12345")  # local demo only
        user.save()
        users[username] = user
        profile = get_profile(user)
        profile.display_name, profile.primary_exam = name, exam
        profile.target_score, profile.onboarded_at = 6.5, now
        profile.save()
        join(user, tenant, "student")
        request = SimpleNamespace(user=user, auth_context={"tenant_id": tenant.pk})
        questions = Question.objects.filter(tenant=None).exclude(
            question_type__section="speaking"
        )
        for n in range(sessions):
            when = now - timedelta(days=last + 2 * (sessions - 1 - n), hours=1)
            chosen = adaptive.build_session(user, exam, questions, minutes=30)
            attempt = start_adaptive(request, exam, chosen)
            finish(attempt, when, min(0.9, chance + 0.03 * n), rng)
        if username in ("anjali", "prakash"):
            attempt = start_pack(request, pack)
            finish(attempt, now - timedelta(hours=3), chance + 0.1, rng)
    today = timezone.localdate()
    assign(
        tenant, [pack], [users[u] for u in ("anjali", "prakash", "sunita")],
        everyone=False, by=teacher, due_on=today + timedelta(days=4),
        note="Do it in one sitting.",
    )  # fmt: skip
    assign(
        tenant, [pack], [users["dipesh"]],
        everyone=False, by=teacher, due_on=today - timedelta(days=2),
    )  # fmt: skip
    return len(users)
