"""Seed the PTE Academic / PTE Core bank and mocks from `pte_content`."""

import hashlib
import random
import re

from .models import Exam, Question, QuestionType, Section
from .pte_content import listening, speaking, writing_reading
from .seeding import QuestionSeeder, seed_pack, seed_timings

S, W, R, L = Section.SPEAKING, Section.WRITING, Section.READING, Section.LISTENING
E = QuestionType.Engine
BANK = {**speaking.ITEMS, **writing_reading.ITEMS, **listening.ITEMS}

# code, name, section, engine, seconds per item in practice, previous (broken) default
TYPES = [
    ("RA", "Read Aloud", S, E.SPEAKING_AUDIO, 90, 40),
    ("RS", "Repeat Sentence", S, E.SPEAKING_AUDIO, 40, 15),
    ("DI", "Describe Image", S, E.SPEAKING_AUDIO, 85, 40),
    ("RL", "Re-tell Lecture", S, E.SPEAKING_AUDIO, 120, 40),
    ("ASQ", "Answer Short Question", S, E.SPEAKING_AUDIO, 30, 10),
    ("SGD", "Summarize Group Discussion", S, E.SPEAKING_AUDIO, 210, None),
    ("RTS", "Respond to a Situation", S, E.SPEAKING_AUDIO, 95, 40),
    ("SWT", "Summarize Written Text", W, E.WRITING_TEXT, 600, None),
    ("WE", "Write Essay", W, E.WRITING_TEXT, 1200, None),
    ("WEM", "Write Email", W, E.WRITING_TEXT, 540, None),
    ("RW_FIB", "Reading & Writing: Fill in the Blanks", R, E.FIB_DROPDOWN, 120, None),
    ("MCM_R", "Multiple Choice, Multiple Answers (Reading)", R, E.MCQ_MULTI, 120, None),
    ("RO", "Re-order Paragraphs", R, E.REORDER, 150, None),
    ("R_FIB", "Reading: Fill in the Blanks", R, E.FIB_DRAG, 120, None),
    ("MCS_R", "Multiple Choice, Single Answer (Reading)", R, E.MCQ_SINGLE, 90, None),
    ("SST", "Summarize Spoken Text", L, E.WRITING_TEXT, 600, None),
    ("MCM_L", "Multiple Choice, Multiple Answers (Listening)", L, E.MCQ_MULTI, 120, 90),
    ("FIB_L", "Listening: Fill in the Blanks", L, E.FIB_TEXT, 90, 60),
    ("HCS", "Highlight Correct Summary", L, E.MCQ_SINGLE, 120, 90),
    ("MCS_L", "Multiple Choice, Single Answer (Listening)", L, E.MCQ_SINGLE, 90, 60),
    ("SMW", "Select Missing Word", L, E.MCQ_SINGLE, 60, None),
    ("HIW", "Highlight Incorrect Words", L, E.HIW, 75, 60),
    ("WFD", "Write from Dictation", L, E.DICTATION, 60, None),
]
NOT_IN = {"PTE_ACADEMIC": {"WEM"}, "PTE_CORE": {"RL", "SGD", "WE", "HCS"}}

# Typical published ranges; the middle of each range is used as the standard.
TIMINGS = {
    "PTE_ACADEMIC": [
        (S, 2400, 0, "Part 1 is 76–84 min in total: about 40 min speaking tasks."),
        (W, 2400, 0, "Part 1 continued: 2 summaries (10 min each) + essay (20 min)."),
        (R, 1680, 0, "Part 2: 22–30 min."),
        (L, 2100, 0, "Part 3: 31–39 min."),
    ],
    "PTE_CORE": [
        (S, 1680, 0, "Part 1 is 50–65 min in total: about 28 min speaking tasks."),
        (W, 1740, 0, "Part 1 continued: 2 summaries (10 min each) + email (9 min)."),
        (R, 1920, 0, "Part 2: 27–37 min."),
        (L, 1800, 0, "Part 3: 22–37 min."),
    ],
}
SPEAK = {  # code: (instructions, prep, record)
    "RA": ("Read the text below aloud as naturally and clearly as possible.", 35, 40),
    "RS": ("Listen to the sentence, then repeat it exactly as you heard it.", 1, 15),
    "DI": ("Look at the image, then describe it in detail.", 25, 40),
    "RL": ("Listen to the lecture, then retell it in your own words.", 10, 40),
    "ASQ": ("Listen to the question and give a simple, short answer.", 1, 10),
    "SGD": ("Listen to the discussion, then summarise it in your own words.", 10, 120),
    "RTS": ("Read the situation and respond as you would in real life.", 20, 40),
}
GAP = re.compile(r"\{([^}]+)\}")
SWAP = re.compile(r"\[([^|\]]+)\|([^\]]+)\]")


def _rng(text):
    return random.Random(hashlib.sha256(text.encode()).digest())


def _options(texts):
    return [{"id": chr(97 + i), "text": t} for i, t in enumerate(texts)]


def _speaking(code, row):
    how, prep, record = SPEAK[code]
    stem = {"instructions": how, "prep_sec": prep, "record_sec": record}
    if code == "RA":
        stem["prompt"] = row[2]
        return {"stem": stem, "meta": {"reference_text": row[2]}}
    if code == "RS":
        return {
            "stem": stem,
            "meta": {"reference_text": row[2]},
            "turns": [("Speaker", row[2])],
        }
    if code == "DI":
        return {"stem": stem, "meta": {"key_points": row[3]}, "image": row[2]}
    if code == "ASQ":
        return {
            "stem": stem,
            "key": {"spoken": row[3]},
            "turns": [("Speaker", row[2])],
        }
    if code == "RTS":
        stem["prompt"] = row[2]
        return {"stem": stem, "meta": {"key_points": row[3]}}
    return {"stem": stem, "meta": {"key_points": row[4]}, "turns": row[3]}


def _writing(code, row, core):
    limits = {
        "SWT": (25, 50) if core else (5, 75),
        "WE": (200, 300),
        "WEM": (50, 120),
        "SST": (20, 30) if core else (50, 70),
    }
    low, high = limits[code]
    how = {
        "SWT": f"Read the passage and summarise it in {low}–{high} words"
        + ("." if core else ", using one sentence."),
        "WE": "Write an essay of 200–300 words. You have 20 minutes.",
        "WEM": "Write an email of 50–120 words. Cover all of the points.",
        "SST": f"Listen, then write a summary of {low}–{high} words.",
    }[code]
    stem = {"instructions": how, "min_words": low, "max_words": high}
    if code == "SWT" and not core:
        stem["one_sentence"] = True
    meta = {"key_points": row[3]}
    if code == "SST":
        return {"stem": stem, "meta": meta, "turns": [("Lecturer", row[2])]}
    stem["prompt"] = row[2]
    return {"stem": stem, "meta": meta}


def _gaps(code, row):
    answers, blanks = {}, []

    def dropdown(match):
        n = str(len(answers) + 1)
        words = match[1].split("/")
        answers[n] = words[0]
        if code == "RW_FIB":
            options = words[:]
            _rng(row[2] + n).shuffle(options)
            blanks.append({"id": n, "options": options})
        return f"{{{n}}}"

    text = GAP.sub(dropdown, row[2])
    key = {"blanks": {k: [v] for k, v in answers.items()}}
    if code == "RW_FIB":
        stem = {
            "instructions": "Choose the best word for each gap.",
            "text": text,
            "blanks": blanks,
        }
        return {"stem": stem, "key": key}
    if code == "R_FIB":
        bank = list(dict.fromkeys([*answers.values(), *row[3]]))
        _rng(row[2]).shuffle(bank)
        stem = {
            "instructions": "Drag words from the box into the gaps. "
            "There are more words than you need.",
            "text": text,
            "bank": bank,
        }
        return {"stem": stem, "key": key}
    stem = {
        "instructions": "Listen and type the missing words.",
        "text": text,
        "word_limit": 1,
    }
    return {"stem": stem, "key": key, "turns": [("Speaker", GAP.sub(r"\1", row[2]))]}


def _reorder(row):
    ids = [
        hashlib.sha256(f"{row[2][0]}|{i}".encode()).hexdigest()[:6]
        for i in range(len(row[2]))
    ]
    paragraphs = [{"id": i, "text": t} for i, t in zip(ids, row[2])]
    rng = _rng(row[2][0])
    while [p["id"] for p in paragraphs] == ids:
        rng.shuffle(paragraphs)
    stem = {
        "instructions": "Put the paragraphs in the correct order.",
        "paragraphs": paragraphs,
    }
    return {"stem": stem, "key": {"order": ids}}


def _choice(code, row):
    listening = code in ("MCM_L", "MCS_L", "HCS", "SMW")
    prompts = {
        "HCS": "Choose the paragraph that best summarises the recording.",
        "SMW": "The end of the recording has been replaced by a tone. "
        "Choose the words that complete it.",
    }
    if code in prompts:
        prompt, options, correct = prompts[code], row[3], row[4]
    else:
        prompt, options, correct = row[3], row[4], row[5]
    many = isinstance(correct, list)
    how = (
        "Choose all the correct answers. Wrong choices lose marks."
        if many
        else "Choose the single best answer."
    )
    stem = {"instructions": how, "prompt": prompt, "options": _options(options)}
    if not listening:
        stem["passage"] = row[2]
    out = {
        "stem": stem,
        "key": {
            "correct": [chr(97 + c) for c in correct] if many else chr(97 + correct)
        },
    }
    if listening:
        out["turns"] = [("Speaker", row[2])]
        if code == "SMW":
            out["turns"].append(("BEEP", ""))
    return out


def build(code, row, core=False):
    """One content row → keyword arguments for QuestionSeeder.upsert."""
    if code in SPEAK:
        out = _speaking(code, row)
    elif code in ("SWT", "WE", "WEM", "SST"):
        out = _writing(code, row, core)
    elif code in ("RW_FIB", "R_FIB", "FIB_L"):
        out = _gaps(code, row)
    elif code == "RO":
        out = _reorder(row)
    elif code == "HIW":
        spoken, shown = SWAP.sub(r"\1", row[2]), SWAP.sub(r"\2", row[2])
        wrong = [
            i for i, (a, b) in enumerate(zip(spoken.split(), shown.split())) if a != b
        ]
        out = {
            "stem": {
                "instructions": "Click the words that differ from the recording.",
                "transcript": shown,
            },
            "key": {"incorrect_indices": wrong},
            "turns": [("Speaker", spoken)],
        }
    elif code == "WFD":
        out = {
            "stem": {"instructions": "Listen and type the sentence exactly."},
            "key": {"sentence": row[2]},
            "turns": [("Speaker", row[2])],
        }
    else:
        out = _choice(code, row)
    out.setdefault("key", {})
    out.update(difficulty=row[0], topic=row[1])
    return out


def seed_pte(counts, tags, store):
    for exam in Exam.objects.filter(kind=Exam.Kind.PTE):
        core = exam.code == "PTE_CORE"
        seed_timings(exam, TIMINGS.get(exam.code, TIMINGS["PTE_ACADEMIC"]))
        seeder = QuestionSeeder(exam, tags, store)
        packs = {"mock1": [], "mock2": []}
        labels = dict(Section.choices)
        for code, name, section, engine, seconds, legacy in TYPES:
            if code in NOT_IN.get(exam.code, ()):
                continue
            if core and code == "SST":
                seconds = 480
            qtype, created = QuestionType.objects.get_or_create(
                exam=exam,
                code=code,
                defaults={
                    "name": name,
                    "section": section,
                    "engine": engine,
                    "default_time_sec": seconds,
                },
            )
            if not created and qtype.default_time_sec in (None, legacy):
                qtype.default_time_sec = seconds
                qtype.save(update_fields=["default_time_sec", "updated_at"])
            counts["question_types"] += 1
            for group, rows in BANK[code].items():
                for n, row in enumerate(rows, start=1):
                    label = dict(tags_labels(tags)).get(row[1], labels[section])
                    title = f"{name} {n}: {label}"
                    if group != "practice":
                        title = f"Mock {group[-1]} – {title}"
                    question = seeder.upsert(
                        qtype,
                        title,
                        pool=Question.Pool.PRACTICE
                        if group == "practice"
                        else Question.Pool.MOCK,
                        prediction=group == "practice" and n == 2,
                        **build(code, row, core),
                    )
                    counts["questions"] += 1
                    if group != "practice":
                        packs[group].append((section, question, None))
        seeder.retire_others()
        exam.mock_packs.filter(slug__startswith="demo-mock-", tenant=None).update(
            is_active=False
        )
        seed_pack(
            exam,
            "mock-test-1",
            f"{exam.name} Mock Test 1",
            True,
            packs["mock1"],
            linear=True,
        )
        short = {}
        for section in (S, W, R, L):
            seconds = sum(
                q.question_type.default_time_sec
                for s, q, _ in packs["mock2"]
                if s == section
            )
            short[section] = (-(-seconds // 60) * 60, 0)
        seed_pack(
            exam,
            "short-mock-2",
            f"{exam.name} Short Mock 2",
            False,
            packs["mock2"],
            linear=True,
            timings=short,
        )
        counts["mock_packs"] += 2


def tags_labels(tags):
    return ((slug, tag.label) for slug, tag in tags.items())
