"""Build and edit a client's own mocks from the question bank."""

import random
import uuid
from collections import Counter, defaultdict

from django.db import transaction
from django.db.models import Max, Q

from catalog.access import client_keys, is_open
from catalog.demo import SECTION_ORDER
from catalog.models import MockPack, MockPackItem, MockPackSection, Question, Section

LEVELS = {
    "any": ("Mixed", 1, 5),
    "easy": ("Easy (1–2)", 1, 2),
    "medium": ("Medium (3)", 3, 3),
    "hard": ("Hard (4–5)", 4, 5),
}
LABELS = dict(Section.choices)


def size(question):
    """How many numbered questions a set contains (an essay counts as one)."""
    return len((question.stem or {}).get("items") or []) or 1


def sections_of(exam):
    return [str(s) for s in SECTION_ORDER[exam.kind]]


def bank(tenant, exam):
    """Questions this client may use: its own, practice ones and mocks it has open."""
    keys = client_keys(tenant.pk)
    platform = MockPack.objects.filter(exam=exam, tenant=None, is_active=True)
    closed = [p.pk for p in platform if not is_open(p, keys, tenant.pk)]
    return (
        Question.objects.filter(exam=exam, is_active=True)
        .filter(Q(tenant=None) | Q(tenant=tenant))
        .exclude(
            pk__in=MockPackItem.objects.filter(pack_id__in=closed).values("question")
        )
        .select_related("question_type")
    )


def availability(tenant, exams):
    """{exam id: {section: {level name: number of questions}}} for the form."""
    out = {}
    for exam in exams:
        table = {s: Counter() for s in sections_of(exam)}
        for q in bank(tenant, exam):
            row = table.get(q.question_type.section)
            if row is None:
                continue
            for name, (_, low, high) in LEVELS.items():
                if low <= q.difficulty <= high:
                    row[name] += size(q)
        out[exam.pk] = {s: dict(row) for s, row in table.items()}
    return out


def pick(candidates, wanted, rng):
    """Question sets that add up to `wanted` questions, with varied types.

    Sets can't be split, so the total may be slightly under or over when no
    combination fits exactly.
    """
    by_type = defaultdict(list)
    for q in candidates:
        by_type[q.question_type_id].append(q)
    for rows in by_type.values():
        rng.shuffle(rows)
        # Prefer practice questions, so the platform mocks stay fresh.
        rows.sort(key=lambda q: q.pool == Question.Pool.MOCK)
    order = []
    types = sorted(by_type)
    rng.shuffle(types)
    while any(by_type.values()):
        order += [by_type[t].pop(0) for t in types if by_type[t]]
    biggest = max((size(q) for q in order), default=0)
    best = {0: ()}  # total questions → chosen positions, best variety first

    def variety(chosen):
        return (len({order[i].question_type_id for i in chosen}), -sum(chosen))

    for i, q in enumerate(order):
        for total, chosen in list(best.items()):
            new = total + size(q)
            if new > wanted + biggest:
                continue
            option = (*chosen, i)
            if new not in best or variety(option) > variety(best[new]):
                best[new] = option
    total = min(best, key=lambda t: (t == 0, abs(t - wanted), t > wanted))
    return [order[i] for i in best[total]]


@transaction.atomic
def create(tenant, exam, title, plan, seed=None):
    """plan = [{"section", "questions", "minutes", "level"}] → a new client mock."""
    rng = random.Random(seed)
    pool = defaultdict(list)
    for q in bank(tenant, exam):
        pool[q.question_type.section].append(q)
    pack = MockPack.objects.create(
        exam=exam,
        tenant=tenant,
        slug=f"client-{uuid.uuid4().hex[:12]}",
        title=title,
        navigation_policy={"linear": exam.kind == exam.Kind.PTE},
        structure=plan,
    )
    order = 0
    for position, row in enumerate(plan, start=1):
        _, low, high = LEVELS[row["level"]]
        fits = [q for q in pool[row["section"]] if low <= q.difficulty <= high]
        MockPackSection.objects.create(
            pack=pack,
            section=row["section"],
            order=position,
            duration_sec=row["minutes"] * 60,
            extra_sec=0,
        )
        for q in arrange(pick(fits, row["questions"], rng)):
            order += 1
            MockPackItem.objects.create(
                pack=pack, question=q, order=order, section_code=row["section"]
            )
    return pack


def arrange(questions):
    return sorted(questions, key=lambda q: (q.question_type_id, q.difficulty, q.title))


def spare(pack, section):
    """Bank questions for a section that are not in the mock yet."""
    return (
        bank(pack.tenant, pack.exam)
        .filter(question_type__section=section)
        .exclude(pk__in=pack.items.values("question"))
    )


def swap(item, seed=None):
    """Replace a question by another of the same type, at the nearest level."""
    options = list(
        spare(item.pack, item.section_code).filter(
            question_type=item.question.question_type
        )
    )
    if not options:
        return None
    random.Random(seed).shuffle(options)
    item.question = min(
        options,
        key=lambda q: (
            q.pool == Question.Pool.MOCK,
            abs(q.difficulty - item.question.difficulty),
            abs(size(q) - size(item.question)),
        ),
    )
    item.save(update_fields=["question"])
    return item.question


def add(pack, question):
    """Append to its section and keep the sections in exam order."""
    section = question.question_type.section
    last = pack.items.aggregate(n=Max("order"))["n"] or 0
    MockPackItem.objects.create(
        pack=pack, question=question, order=last + 1, section_code=section
    )
    MockPackSection.objects.get_or_create(
        pack=pack,
        section=section,
        defaults={"order": sections_of(pack.exam).index(section) + 1},
    )
    reorder(pack)


@transaction.atomic
def reorder(pack):
    rank = {s: i for i, s in enumerate(sections_of(pack.exam))}
    items = sorted(pack.items.all(), key=lambda i: (rank[i.section_code], i.order))
    for n, item in enumerate(items, start=1):  # two passes: orders are unique
        item.order = 10_000 + n
    MockPackItem.objects.bulk_update(items, ["order"])
    for n, item in enumerate(items, start=1):
        item.order = n
    MockPackItem.objects.bulk_update(items, ["order"])
