"""Item scorers for the objective question types (exact, rule-based marking).

Writing and Speaking live in `scoring.productive`.

Every scorer returns an `item_score` dict:
  raw, max_raw, scaled (0-100), scorer, details[] (review rows), traits{}, band, flags[]
"""

import re

from catalog.models import QuestionType

E = QuestionType.Engine
PRODUCTIVE = {E.WRITING_TEXT, E.SPEAKING_AUDIO}
ARTICLES = {"a", "an", "the"}
WORD = re.compile(r"[\w'’-]+")


def words(text):
    return WORD.findall(text or "")


NUMBER_WORDS = {
    w: str(i)
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen "
        "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
    )
}
NUMBER_WORDS |= {
    "thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70",
    "eighty": "80", "ninety": "90",
}  # fmt: skip


def norm(value, cfg):
    text = str(value or "").lower().replace("’", "'").replace("–", "-")
    text = re.sub(r"\s+", " ", text).strip(" .,;:!?\"'£$€%")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    parts = text.split(" ")
    if cfg.get("ignore_articles") and len(parts) > 1 and parts[0] in ARTICLES:
        text = " ".join(parts[1:])
    return NUMBER_WORDS.get(text, text)


def show(value):
    if isinstance(value, list):
        return " / ".join(str(v) for v in value) or "—"
    return str(value) if value not in (None, "") else "—"


def _result(raw, max_raw, details, scorer="det", **extra):
    scaled = round(100.0 * raw / max_raw, 1) if max_raw else 0.0
    return {
        "raw": raw,
        "max_raw": max_raw,
        "scaled": scaled,
        "scorer": scorer,
        "details": details,
        **extra,
    }


def _labels(stem):
    labels = {}
    for it in stem.get("items") or []:
        key = str(it.get("n", it.get("id")))
        labels[key] = f"{key}. {it.get('text', '')}".strip()
    for st in stem.get("statements") or []:
        labels[str(st["id"])] = f"{st['id']}. {st['text']}"
    return labels


def _option_text(stem):
    out = {}
    for opt in stem.get("options") or []:
        if isinstance(opt, dict):
            out[str(opt["id"])] = opt.get("text", opt["id"])
    return out


def matches(given, expected, cfg, limit=None):
    if isinstance(given, list):
        given = " ".join(str(g) for g in given)
    value = norm(given, cfg)
    if limit and cfg.get("enforce_word_limit") and len(words(value)) > limit:
        return False
    options = expected if isinstance(expected, list) else [expected]
    return bool(value) and any(value == norm(o, cfg) for o in options)


def _key_map(key):
    for name in ("answers", "blanks", "pairs"):
        if isinstance(key.get(name), dict):
            return key[name]
    if "correct" in key and not isinstance(key["correct"], list):
        return {"answer": key["correct"]}
    return None


def _mcq_multi(stem, key, response, cfg):
    correct = {str(c) for c in key.get("correct", [])}
    chosen = {str(c) for c in (response.get("answer") or [])}
    hits = len(correct & chosen)
    if not correct:
        return _result(0, 0, [])
    if cfg.get("multi_mcq_scheme") == "all_or_nothing":
        raw = len(correct) if chosen == correct else 0
    else:
        raw = max(0, hits - len(chosen - correct))
    text = _option_text(stem)
    row = {
        "label": "Answer",
        "given": show([text.get(c, c) for c in sorted(chosen)]),
        "expected": show([text.get(c, c) for c in sorted(correct)]),
        "correct": chosen == correct,
    }
    return _result(raw, len(correct), [row])


def _reorder(stem, key, response, cfg):
    expected = [str(i) for i in key.get("order", [])]
    given = [str(i) for i in (response.get("order") or [])]
    if cfg.get("reorder_scheme") == "exact":
        raw, max_raw = (1 if given == expected else 0), 1
    else:
        pairs = set(zip(expected, expected[1:]))
        raw = sum(1 for p in zip(given, given[1:]) if p in pairs)
        max_raw = max(len(expected) - 1, 0)
    text = {p["id"]: p["text"] for p in stem.get("paragraphs", [])}
    row = {
        "label": "Paragraph order",
        "given": show([text.get(i, i) for i in given]),
        "expected": show([text.get(i, i) for i in expected]),
        "correct": given == expected,
    }
    return _result(raw, max_raw, [row])


def _hiw(stem, key, response, cfg):
    incorrect = {int(i) for i in key.get("incorrect_indices", [])}
    chosen = {int(i) for i in (response.get("selected") or []) if str(i).isdigit()}
    hits = len(incorrect & chosen)
    raw = max(0, hits - len(chosen - incorrect))
    shown = (stem.get("transcript") or "").split()

    def pick(idx):
        return [shown[i] for i in sorted(idx) if i < len(shown)]

    row = {
        "label": "Highlighted words",
        "given": show(pick(chosen)),
        "expected": show(pick(incorrect)),
        "correct": chosen == incorrect,
    }
    return _result(raw, len(incorrect), [row])


def _lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1]


def _dictation(stem, key, response, cfg):
    ref = [w.lower() for w in words(key.get("sentence", ""))]
    hyp = [w.lower() for w in words(response.get("answer", ""))]
    if cfg.get("wfd_scheme") == "bag":
        pool = list(hyp)
        raw = 0
        for w in ref:
            if w in pool:
                pool.remove(w)
                raw += 1
    else:
        raw = _lcs(ref, hyp)
    row = {
        "label": "Sentence",
        "given": show(response.get("answer")),
        "expected": key.get("sentence", ""),
        "correct": raw == len(ref) and len(hyp) == len(ref),
    }
    return _result(raw, len(ref), [row])


def _per_question(stem, key, response, cfg):
    mapping = _key_map(key) or {}
    labels = _labels(stem)
    text = _option_text(stem)
    limit = stem.get("word_limit")
    rows, raw = [], 0
    for qkey, expected in mapping.items():
        qkey = str(qkey)
        given = response.get(qkey, "")
        ok = matches(given, expected, cfg, limit)
        raw += ok
        rows.append(
            {
                "label": labels.get(qkey) or ("Answer" if qkey == "answer" else qkey),
                "given": show(text.get(str(given), given)),
                "expected": show(
                    [text.get(str(e), e) for e in expected]
                    if isinstance(expected, list)
                    else text.get(str(expected), expected)
                ),
                "correct": ok,
            }
        )
    return _result(raw, len(mapping), rows)


def deterministic(engine, stem, key, response, cfg):
    response = response if isinstance(response, dict) else {}
    if engine == E.MCQ_MULTI:
        return _mcq_multi(stem, key, response, cfg)
    if engine == E.REORDER:
        return _reorder(stem, key, response, cfg)
    if engine == E.HIW:
        return _hiw(stem, key, response, cfg)
    if engine == E.DICTATION:
        return _dictation(stem, key, response, cfg)
    return _per_question(stem, key, response, cfg)


def snap_half(x):
    return int(x * 2 + 0.5) / 2
