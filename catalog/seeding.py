"""Shared helpers for the seeded question bank (idempotent, edit-safe)."""

import hashlib
import json

from .models import (
    MockPack,
    MockPackItem,
    MockPackSection,
    Question,
    SectionTiming,
    Tag,
)

TOPICS = [
    ("education", "Education"),
    ("environment", "Environment"),
    ("technology", "Technology"),
    ("science", "Science"),
    ("health", "Health"),
    ("culture", "Culture"),
    ("travel", "Travel"),
    ("economy", "Economy"),
    ("society", "Society"),
    ("food", "Food"),
    ("work", "Work"),
    ("energy", "Energy"),
]
PLACEHOLDER_NOTE = "Placeholder; verify."


def seed_tags():
    tags = {}
    for slug, label in TOPICS:
        tags[slug], _ = Tag.objects.get_or_create(
            slug=slug, defaults={"label": label, "kind": Tag.Kind.TOPIC}
        )
    tags["prediction"], _ = Tag.objects.get_or_create(
        slug="prediction", defaults={"label": "Prediction", "kind": Tag.Kind.PREDICTION}
    )
    return tags


def seed_timings(exam, rows):
    """rows = [(section, seconds, extra, note)]; admin edits are never overwritten."""
    for order, (section, seconds, extra, note) in enumerate(rows):
        values = {
            "order": order,
            "duration_sec": seconds,
            "extra_sec": extra,
            "notes": note,
        }
        timing, created = SectionTiming.objects.get_or_create(
            exam=exam, section=section, defaults=values
        )
        if not created and timing.notes == PLACEHOLDER_NOTE:
            for field, value in values.items():
                setattr(timing, field, value)
            timing.save()


class QuestionSeeder:
    """Upserts questions. A question is rewritten only when its seed changed, so
    edits made in the admin survive another `populate`."""

    def __init__(self, exam, tags, store):
        self.exam, self.tags, self.store = exam, tags, store
        self.existing = {
            (q.question_type_id, q.title): q
            for q in Question.objects.filter(exam=exam, tenant=None)
        }
        self.kept = set()

    def upsert(
        self,
        qtype,
        title,
        *,
        stem,
        key,
        meta=None,
        difficulty=3,
        topic=None,
        pool=Question.Pool.PRACTICE,
        prediction=False,
        turns=None,
        image=None,
        explanations=None,
    ):
        audio = self.store.get("audio", [list(t) for t in turns]) if turns else None
        picture = self.store.get("image", image) if image else None
        meta = dict(meta or {})
        if turns:
            spoken = [(s, t) for s, t in turns if t]
            named = len({s for s, _ in spoken}) > 1
            meta["transcript"] = "\n".join(
                f"{s}: {t}" if named else t for s, t in spoken
            )
        raw = json.dumps(
            [
                stem,
                key,
                meta,
                difficulty,
                topic,
                pool,
                str(audio and audio.pk),
                str(picture and picture.pk),
            ],
            sort_keys=True,
        )
        digest = hashlib.sha256(raw.encode()).hexdigest()[:16]
        meta["_seed"] = digest
        if picture:
            stem = {**stem, "_image_asset": str(picture.pk)}
        question = self.existing.get((qtype.pk, title))
        if question is None or (question.scorer_meta or {}).get("_seed") != digest:
            if question is None:
                question = Question(exam=self.exam, question_type=qtype, title=title)
            else:
                question.version += 1
            question.stem, question.answer_key = stem, key
            question.scorer_meta, question.difficulty = meta, difficulty
            question.explanations = explanations or {}
            question.pool, question.is_prediction = pool, prediction
            question.origin, question.is_active = Question.Origin.SEED, True
            question.audio, question.topic = audio, self.tags.get(topic)
            question.save()
            tags = [self.tags[topic]] if topic in self.tags else []
            question.tags.set(tags + ([self.tags["prediction"]] if prediction else []))
            self.existing[(qtype.pk, title)] = question
        self.kept.add(question.pk)
        return question

    def retire_others(self):
        """Hide older seed questions; past attempts keep pointing at them."""
        Question.objects.filter(
            exam=self.exam, tenant=None, origin=Question.Origin.SEED, is_active=True
        ).exclude(pk__in=self.kept).update(is_active=False)


def seed_pack(exam, slug, title, is_free, entries, *, linear=False, timings=None):
    """entries = [(section, question, part)]; timings = {section: (sec, extra)}."""
    pack, _ = MockPack.objects.update_or_create(
        exam=exam,
        slug=slug,
        tenant=None,
        defaults={
            "title": title,
            "is_free": is_free,
            "is_active": True,
            "navigation_policy": {"linear": linear},
        },
    )
    wanted = [(i, q.pk, s, p) for i, (s, q, p) in enumerate(entries, start=1)]
    current = list(
        pack.items.order_by("order").values_list(
            "order", "question_id", "section_code", "part"
        )
    )
    if wanted != current:
        MockPackItem.objects.filter(
            question_id__in=[w[1] for w in wanted], pack__tenant=None
        ).delete()
        pack.items.all().delete()
        MockPackItem.objects.bulk_create(
            MockPackItem(pack=pack, order=o, question_id=q, section_code=s, part=p)
            for o, q, s, p in wanted
        )
    for order, (section, (seconds, extra)) in enumerate((timings or {}).items()):
        MockPackSection.objects.get_or_create(
            pack=pack,
            section=section,
            defaults={"order": order, "duration_sec": seconds, "extra_sec": extra},
        )
    return pack
