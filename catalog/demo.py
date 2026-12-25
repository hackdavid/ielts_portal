"""Idempotent local question bank: original practice content, no exam material."""

from django.db import transaction

from .ielts_seed import seed_ielts
from .models import Exam, Section
from .pte_seed import seed_pte
from .seed_media import MediaStore
from .seeding import seed_tags

S, W, R, L = Section.SPEAKING, Section.WRITING, Section.READING, Section.LISTENING
SECTION_ORDER = {Exam.Kind.PTE: [S, W, R, L], Exam.Kind.IELTS: [L, R, W, S]}


@transaction.atomic
def seed():
    tags, store = seed_tags(), MediaStore()
    counts = {"question_types": 0, "questions": 0, "mock_packs": 0}
    seed_pte(counts, tags, store)
    seed_ielts(counts, tags, store)
    counts["media_files"] = len(store.assets)
    counts["missing_media"] = len({key for _, key, _ in store.missing})
    seed.missing = store.missing
    return counts
