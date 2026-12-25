"""Seed realistic (original) IELTS content, real-exam timings and mocks."""

from .ielts_content.extra import (
    LISTENING_EXTRA,
    LISTENING_MOCK_2,
    READING_EXTRA,
    READING_MOCK_2,
    SPEAKING_EXTRA,
    SPEAKING_MOCK_2,
    TASK1_EXTRA,
    TASK2_MOCK_2,
    WRITING_EXTRA,
    WRITING_MOCK_2,
)
from .ielts_content.listening import LISTENING_MOCK_1, LISTENING_PRACTICE
from .ielts_content.reading import READING_ACADEMIC, READING_GENERAL, READING_PRACTICE
from .ielts_content.scripts import PARK_MAP, SCRIPTS
from .ielts_content.writing_speaking import (
    SPEAKING_MOCK_1,
    SPEAKING_PRACTICE,
    WRITING_ACADEMIC,
    WRITING_GENERAL,
    WRITING_PRACTICE,
)
from .models import Exam, Question, QuestionType, Section
from .seeding import QuestionSeeder, seed_pack, seed_timings

S, W, R, L = Section.SPEAKING, Section.WRITING, Section.READING, Section.LISTENING
E = QuestionType.Engine

LISTENING_SET, READING_SET = 600, 1200
CATEGORIES = [
    ("L_MCQ", "Multiple choice", L, E.MCQ_SINGLE, LISTENING_SET),
    ("L_MATCH", "Matching", L, E.MATCHING, LISTENING_SET),
    ("L_MAP", "Plan / map / diagram labelling", L, E.MAP_LABEL, LISTENING_SET),
    (
        "L_FORM",
        "Form / note / table / flow-chart completion",
        L,
        E.COMPLETION,
        LISTENING_SET,
    ),
    ("L_SENT", "Sentence completion", L, E.FIB_TEXT, LISTENING_SET),
    ("L_SHORT", "Short-answer questions", L, E.FIB_TEXT, LISTENING_SET),
    ("R_MCQ", "Multiple choice", R, E.MCQ_SINGLE, READING_SET),
    ("R_TFNG", "True / False / Not Given", R, E.TFNG, READING_SET),
    ("R_YNNG", "Yes / No / Not Given (writer's views)", R, E.TFNG, READING_SET),
    ("R_MATCH_INFO", "Matching information", R, E.MATCHING, READING_SET),
    ("R_HEAD", "Matching headings", R, E.MATCHING, READING_SET),
    ("R_FEAT", "Matching features", R, E.MATCHING, READING_SET),
    ("R_END", "Matching sentence endings", R, E.MATCHING, READING_SET),
    ("R_SENT", "Sentence completion", R, E.FIB_TEXT, READING_SET),
    (
        "R_SUMM",
        "Summary / note / table / flow-chart completion",
        R,
        E.COMPLETION,
        READING_SET,
    ),
    ("R_DIAG", "Diagram label completion", R, E.MAP_LABEL, READING_SET),
    ("R_SHORT", "Short-answer questions", R, E.FIB_TEXT, READING_SET),
    ("TASK1", "Writing Task 1", W, E.WRITING_TEXT, 1200),
    ("TASK2", "Writing Task 2: Essay", W, E.WRITING_TEXT, 2400),
    ("SP1", "Speaking Part 1: Introduction & interview", S, E.SPEAKING_AUDIO, 300),
    ("SP2", "Speaking Part 2: Long turn (cue card)", S, E.SPEAKING_AUDIO, 240),
    ("SP3", "Speaking Part 3: Discussion", S, E.SPEAKING_AUDIO, 300),
]
TASK1_NAMES = {
    "IELTS_ACADEMIC": "Writing Task 1: Report (graph / table / diagram)",
    "IELTS_GENERAL": "Writing Task 1: Letter",
}
TIMINGS = [
    (L, 1800, 120, "~30 min, 4 parts × 10 questions, then 2 min to check answers."),
    (R, 3600, 0, "60 min incl. transfer, 3 passages, 40 questions."),
    (W, 3600, 0, "Task 1 ~20 min (150+ words), Task 2 ~40 min (250+ words)."),
    (S, 840, 0, "11–14 min: Part 1 4–5, Part 2 3–4 (1 min prep), Part 3 4–5."),
]
MOCKS = {
    "IELTS_ACADEMIC": ("IELTS Academic", READING_ACADEMIC, WRITING_ACADEMIC),
    "IELTS_GENERAL": ("IELTS General Training", READING_GENERAL, WRITING_GENERAL),
}
PRACTICE = (
    LISTENING_PRACTICE
    + LISTENING_EXTRA
    + READING_PRACTICE
    + READING_EXTRA
    + WRITING_EXTRA
    + SPEAKING_PRACTICE
    + SPEAKING_EXTRA
)
SHORT_TIMINGS = {L: (600, 60), R: (1200, 0), W: (3600, 0), S: (720, 0)}
SET_META = (
    "code",
    "part",
    "title",
    "answers",
    "transcript",
    "turns",
    "image",
    "chart",
    "topic",
    "difficulty",
    "key_points",
)
# Older sets have no metadata of their own.
TOPIC_HINTS = {
    "transport": "travel", "cyclist": "environment", "crops": "environment",
    "mindset": "education", "rooftop": "environment", "Greenhill": "environment",
    "tea": "food", "library": "education", "Library": "education",
    "home": "work", "leave": "work", "skill": "education", "Learning": "education",
    "journey": "travel", "tourism": "travel", "Weather": "environment",
    "inventors": "technology", "garden": "environment", "energy": "energy",
    "Leisure": "health", "gym": "health",
}  # fmt: skip


KEY_POINTS = {
    "Household energy use by source, 2000–2020": [
        "gas", "electricity|grid", "solar", "wood|other", "2000", "2020",
        "increase|increased|rose|grew|growth", "decrease|decreased|fell|dropped|declined",
        "overall|in general|in summary",
    ],
    "Library visitors by age group": [
        "under 18|children|young|youngest", "18-60|18–60|adults|working age",
        "over 60|older|elderly|oldest", "2015", "2023",
        "increase|increased|rose|grew", "decrease|decreased|fell|dropped|declined",
        "overall|in general|in summary",
    ],
    "Working from home": [
        "home|remote|remotely", "employees|workers|staff", "companies|company|employers",
        "teamwork|cooperation|colleagues|team", "productive|productivity|efficient",
        "opinion|believe|view|think", "example|instance",
    ],
    "Public transport should be free": [
        "free", "transport|buses|bus|trains", "traffic|congestion|cars",
        "pollution|environment|air", "cost|tax|taxes|money|pay|fund",
        "agree|disagree", "poor|income|everyone|people", "example|instance",
    ],
    "Letter to a neighbour": [
        "dear", "building|work|construction", "noise|noisy|dust|parking|loud",
        "sleep|work|study|baby|children", "suggest|could|would|perhaps",
        "regards|sincerely|wishes|thank",
    ],
}  # fmt: skip


def _topic(data):
    if data.get("topic"):
        return data["topic"]
    return next(
        (t for word, t in TOPIC_HINTS.items() if word in data["title"]), "society"
    )


def _chart(table, title):
    """Turn a simple year table into the graph the task talks about."""

    def number(cell):
        return float(cell.strip("%k"))

    unit = "%" if "%" in table["rows"][0][1] else "thousand"
    return {
        "chart_type": "bar",
        "title": title,
        "x_label": "",
        "y_label": "",
        "unit": unit,
        "categories": [row[0] for row in table["rows"]],
        "series": [
            {"name": col, "values": [number(row[i]) for row in table["rows"]]}
            for i, col in enumerate(table["columns"])
            if i
        ],
    }


def _question(seeder, qtypes, data, pool, index=0):
    stem = {k: v for k, v in data.items() if k not in SET_META and v is not None}
    image = data.get("image") or data.get("chart")
    if data["title"] == "Greenhill Park visitor map":
        image = PARK_MAP
    if image is None and data.get("data_table"):
        image = _chart(data["data_table"], data["title"].split(": ", 1)[-1])
    points = data.get("key_points") or KEY_POINTS.get(data["title"].split(": ", 1)[-1])
    meta = {"key_points": points} if points else {}
    return seeder.upsert(
        qtypes[data["code"]],
        data["title"],
        stem=stem,
        key={"answers": data["answers"]} if data.get("answers") else {},
        meta=meta,
        difficulty=data.get("difficulty") or (3 if pool == Question.Pool.MOCK else 2),
        topic=_topic(data),
        pool=pool,
        prediction=index == 1,
        turns=data.get("turns") or SCRIPTS.get(data["title"]),
        image=image,
    )


def seed_ielts(counts, tags, store):
    for exam in Exam.objects.filter(kind=Exam.Kind.IELTS):
        seed_timings(exam, TIMINGS)
        seeder = QuestionSeeder(exam, tags, store)
        qtypes = {}
        for code, name, section, engine, seconds in CATEGORIES:
            if code == "TASK1":
                name = TASK1_NAMES.get(exam.code, name)
            qtype, _ = QuestionType.objects.update_or_create(
                exam=exam,
                code=code,
                defaults={"name": name, "section": section, "engine": engine},
            )
            if qtype.default_time_sec is None:
                qtype.default_time_sec = seconds
                qtype.save(update_fields=["default_time_sec"])
            qtypes[code] = qtype
            counts["question_types"] += 1
        practice = PRACTICE + TASK1_EXTRA.get(exam.code, [])
        practice += [
            w
            for w in WRITING_PRACTICE
            if w["code"] == "TASK2" or exam.code != "IELTS_GENERAL"
        ]
        seen = {}
        for data in practice:
            index = seen[data["code"]] = seen.get(data["code"], -1) + 1
            _question(seeder, qtypes, data, Question.Pool.PRACTICE, index)
            counts["questions"] += 1
        if exam.code in MOCKS:
            name, reading, writing = MOCKS[exam.code]
            full = (LISTENING_MOCK_1, reading, writing, SPEAKING_MOCK_1)
            short = (
                LISTENING_MOCK_2,
                READING_MOCK_2,
                WRITING_MOCK_2[exam.code] + [TASK2_MOCK_2],
                SPEAKING_MOCK_2,
            )
            for slug, title, free, groups, timings in (
                ("mock-test-1", f"{name} Mock Test 1", True, full, None),
                ("short-mock-2", f"{name} Short Mock 2", False, short, SHORT_TIMINGS),
            ):
                entries = [
                    (
                        section,
                        _question(seeder, qtypes, data, Question.Pool.MOCK),
                        data.get("part"),
                    )
                    for section, group in zip((L, R, W, S), groups)
                    for data in group
                ]
                counts["questions"] += len(entries)
                counts["mock_packs"] += 1
                seed_pack(exam, slug, title, free, entries, timings=timings)
        seeder.retire_others()
