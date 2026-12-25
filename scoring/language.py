"""Deterministic text analysis for Writing answers and spoken transcripts.

No model and no network: word lists, regular-expression grammar checks and
counts. The same text always gets the same marks, in a few milliseconds.
"""

import re
from collections import Counter
from functools import lru_cache

WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?|\d[\d,.]*%?")
SENTENCE = re.compile(r"[^.!?]+(?:[.!?]+|$)")

STOP = set(
    """a about above after again all also am an and any are as at be because been before
    being below between both but by can could did do does doing down during each few for
    from further had has have having he her here hers him his how i if in into is it its
    just like me more most my no nor not now of off on once one only or other our out over
    own people same she should so some such than that the their them then there these they
    this those through to too two under until up very was we were what when where which
    while who whom why will with would you your many much may might must shall us use
    used using get got make made give given write answer reasons examples include any""".split()
)
LINKERS = {
    "adding": ["furthermore", "moreover", "in addition", "additionally", "also", "besides", "as well as"],
    "contrast": ["however", "although", "though", "on the other hand", "nevertheless", "whereas", "in contrast", "despite", "while", "yet", "even so"],
    "cause": ["because", "since", "therefore", "as a result", "consequently", "thus", "hence", "due to", "so that", "this means"],
    "example": ["for example", "for instance", "such as", "in particular", "namely", "to illustrate"],
    "order": ["firstly", "first of all", "to begin with", "secondly", "thirdly", "finally", "lastly", "then", "next", "first", "second"],
    "summary": ["in conclusion", "to conclude", "to sum up", "overall", "in summary", "in short", "in general"],
}  # fmt: skip
SUBORDINATE = re.compile(
    r"\b(because|although|though|which|who|whose|that|if|unless|while|whereas|when|"
    r"where|since|until|after|before|so that|even if|as long as)\b",
    re.I,
)
ACADEMIC = set(
    """accurate achieve acquire adapt adequate affect aid alter alternative analyse analysis
    annual apparent approach appropriate area aspect assess assist assume attitude attribute
    available aware beneficial benefit capable capacity category cause challenge circumstance
    cite claim collapse communicate community compensate complex component comprehensive
    concentrate concept conclude conduct conflict consequence considerable consist constant
    constitute construct consume contact context contrast contribute controversial convince
    cooperate create crucial culture data debate decade decline define demonstrate depend
    derive design despite detect determine develop distinct distribute diverse domestic
    dominate economic economy efficient element emerge emphasis enable encourage enhance
    enormous ensure environment equip essential establish estimate evaluate evidence evolve
    exceed exclude expand expert exploit expose factor feature final finance flexible focus
    function fundamental generate generation global goal guarantee highlight identify ignore
    illustrate impact implement imply impose improve incentive income increase indicate
    individual inevitable influence initial innovate insight institute integrate intense
    interpret invest involve isolate issue justify labour legal likewise limit link maintain
    major majority medical mental method migrate minimise minority modify motivate negative
    network objective obtain obvious occupation occur opinion opportunity option outcome
    overall participate perceive percent period perspective phenomenon physical policy
    population positive potential predict previous primary principle priority process
    productive professional promote proportion prospect psychological publish purchase pursue
    range react reduce region regulate reinforce reject relevant reluctant rely remove
    require research resident resolve resource respond restrict reveal revolution role rural
    secure seek select shift significant similar skill source specific stable statistic
    strategy stress structure substitute sufficient support survey survive sustain
    sustainable technical technique technology tend theory tradition transfer transform
    trend ultimate undergo unique urban valid vary vast vehicle via volunteer welfare whereas
    widespread""".split()
)
IRREGULAR_PLURAL = "people|children|men|women|students|parents|governments|companies|countries|they|we|you"
# (pattern, message). Precise patterns only: a false alarm is worse than a miss.
GRAMMAR = [
    (rf"\b({IRREGULAR_PLURAL})\s+(is|was|has|does)\b", "Use a plural verb: “{0}” needs are / were / have / do."),
    (r"\b(he|she|it)\s+(are|were|have|do|go|want|need|make|give|take|think|say|like|help)\b", "Third person singular: check the verb in “{0}”."),
    (r"\bi\s+(is|are|has|does|goes|wants|thinks)\b", "Check the verb in “{0}”."),
    (r"\b(informations|advices|furnitures|equipments|homeworks|researches|knowledges|luggages|staffs|trafics|traffics|peoples)\b", "“{0}” has no plural form here."),
    (r"\bmore\s+(better|worse|easier|cheaper|faster|bigger|smaller|higher|lower|older|younger|happier|healthier)\b", "Double comparative: “{0}”."),
    (r"\bmost\s+(best|worst|easiest|cheapest|biggest|highest)\b", "Double superlative: “{0}”."),
    (r"\b(discuss|discussed|emphasise|emphasize|mention|mentioned)\s+about\b", "“{0}”: remove “about”."),
    (r"\b(can|could|should|must|will|would|may|might)\s+to\s+\w+", "No “to” after a modal verb: “{0}”."),
    (r"\b(can|could|should|must|will|would|may|might)\s+(goes|has|is|was|makes|gets|helps|does|went|made|gives|takes)\b", "Use the base verb after a modal: “{0}”."),
    (r"\b(much)\s+(people|students|children|countries|problems|reasons|things|jobs|opportunities)\b", "Use “many” with countable nouns: “{0}”."),
    (r"\b(many|several|few|these|those|various)\s+(student|problem|reason|country|thing|job|person|child|benefit|advantage|company|city|way|parent|teacher)\b", "Plural noun needed: “{0}”."),
    (r"\b(this|that|every|each)\s+(students|problems|reasons|countries|things|jobs|children|benefits|advantages|companies|cities|parents|teachers)\b", "Singular and plural do not match: “{0}”."),
    (r"\ba\s+(apple|hour|honest|idea|important|example|increase|interesting|essay|individual|old|easy|effective|economic|educated|environment|opportunity|opinion|office|obvious|employer|employee|enormous|excellent|expensive|extra|issue|improvement|impact|accident|advantage|area|average|adult|alternative|answer)\b", "Use “an”: “{0}”."),
    (r"\ban\s+(university|european|useful|one|unique|uniform|book|big|good|person|student|new|major|job|problem|reason|company|country|city|large|small|better|high|low|great|huge)\b", "Use “a”: “{0}”."),
    (r"\b(didn['’]?t|did not|doesn['’]?t|does not|don['’]?t|do not)\s+(went|made|had|got|came|took|gave|saw|wanted|goes|makes|has|gets|knew|thought|learned|learnt)\b", "Use the base verb after “did / do not”: “{0}”."),
    (r"\b(\w{2,})\s+\1\b", "Repeated word: “{0}”."),
    (r"\bdepends?\s+(of|from|in)\b", "“depend on”, not “{0}”."),
    (r"\bin\s+the\s+other\s+hand\b", "“on the other hand”."),
    (r"\baccording\s+to\s+me\b", "“In my opinion” is more natural than “according to me”."),
    (r"\b(since|from)\s+(last\s+)?(two|three|four|five|six|ten|many|several)\s+years\b", "Use “for” with a length of time: “{0}”."),
    (r"\bone\s+of\s+the\s+(\w+\s+)?(reason|problem|advantage|benefit|person|country|city|way|example|student|thing)\b", "“one of the …” needs a plural noun: “{0}”."),
    (r"\bthere\s+is\s+(many|several|few|two|three|a lot of (people|students|problems|reasons))\b", "Use “there are”: “{0}”."),
    (r"\b(could|should|would|must)\s+of\b", "“{0}” should be “have”."),
    (r"\bstudy\s+hardly\b", "“study hard”."),
    (r"\blooking\s+forward\s+to\s+(meet|see|hear|visit)\b", "“looking forward to” takes an -ing form: “{0}”."),
    (r"\b(enjoy|avoid|suggest|finish|consider)\s+to\s+\w+", "“{0}”: this verb takes an -ing form."),
]  # fmt: skip
OK_DOUBLES = {"that that", "had had", "very very", "bye bye", "ha ha"}
RULES = [(re.compile(p, re.I), m) for p, m in GRAMMAR]
LOWER_I = re.compile(r"(?<![\w.])i(?=\s|['’](?:m|ve|ll|d)\b)")


def words(text):
    return WORD.findall(text or "")


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ramp(x, lo, hi):
    """0 at `lo`, 1 at `hi`, straight line between (works downwards too)."""
    return clamp((x - lo) / (hi - lo))


def stem(word):
    """Very light suffix stripping, enough to match schools/school, studying/study."""
    w = word.lower().replace("’", "'").removesuffix("'s")
    for suffix, keep in (("ies", "y"), ("ied", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):  # fmt: skip
        if w.endswith(suffix) and len(w) - len(suffix) >= 3 and not w.endswith("ss"):
            return w[: -len(suffix)] + keep
    return w


@lru_cache(maxsize=1)
def _dictionary():
    from spellchecker import SpellChecker

    return SpellChecker(language="en", distance=1)


UK_FIXES = [("ise", "ize"), ("ising", "izing"), ("ised", "ized"), ("isation", "ization"), ("ises", "izes"), ("our", "or"), ("ours", "ors"), ("oured", "ored"), ("ouring", "oring"), ("yse", "yze"), ("ysed", "yzed"), ("ysing", "yzing"), ("tre", "ter"), ("tres", "ters"), ("lled", "led"), ("lling", "ling"), ("ller", "ler"), ("ence", "ense"), ("ogue", "og")]  # fmt: skip


EXTRA_WORDS = set(
    """programme programmes online smartphone smartphones wifi app apps website websites
    covid momo momos dal bhat tihar dashain teej trek treks trekking trekkers homestay
    homestays rupees tempo tempos lokta remittance remittances hydropower ebike ebikes
    vlog vlogs blog blogs livestream storey ageing cheque kerb plough""".split()
)


@lru_cache(maxsize=20_000)
def is_word(word):
    w = word.lower().replace("’", "'")
    base = w.removesuffix("'s")
    known = _dictionary()
    if len(base) < 3 or base in ACADEMIC or base in EXTRA_WORDS or "'" in base:
        return True
    if known.known([w, base]):
        return True
    return any(
        base.endswith(uk) and known.known([base[: -len(uk)] + us])
        for uk, us in UK_FIXES
    )


def misspelled(text, allowed=()):
    """Unknown lower-case words. Capitalised words are treated as names."""
    allowed = {w.lower() for w in allowed}
    out = []
    for match in WORD.finditer(text or ""):
        w = match[0]
        if w[0].isdigit() or w[0].isupper() or w.lower() in allowed:
            continue
        if not is_word(w) and w.lower() not in out:
            out.append(w.lower())
    return out


@lru_cache(maxsize=5_000)
def suggestion(word):
    fix = _dictionary().correction(word)
    return fix if fix and fix != word else None


def grammar_issues(text, *, spoken=False):
    found = []
    for pattern, message in RULES:
        for match in pattern.finditer(text):
            hit = match[0].strip()
            if hit.lower() in OK_DOUBLES:
                continue
            found.append({"at": match.start(), "message": message.replace("{0}", hit)})
    if not spoken:
        for match in LOWER_I.finditer(text):
            found.append({"at": match.start(), "message": "Write “I” with a capital."})
        for match in re.finditer(r"[.!?]\s+([a-z])\w*", text):
            found.append(
                {"at": match.start(), "message": "Start each sentence with a capital."}
            )
        stripped = text.strip()
        if stripped and stripped[-1] not in ".!?\"'”)":
            last = stripped.splitlines()[-1]
            if len(words(last)) > 5:
                found.append(
                    {
                        "at": len(stripped),
                        "message": "End the last sentence with a full stop.",
                    }
                )
    return sorted(found, key=lambda f: f["at"])


def coverage(text, key_points):
    """Share of idea groups ("bus|coach") that the text mentions."""
    if not key_points:
        return None, []
    lowered = " ".join((text or "").lower().replace("’", "'").split())
    stems = {stem(w) for w in words(lowered)}
    missing = []
    for group in key_points:
        options = group.lower().split("|")
        if not any(
            (o in lowered) if " " in o or "-" in o else (stem(o) in stems)
            for o in options
        ):
            missing.append(options[0])
    return 1 - len(missing) / len(key_points), missing


def topic_words(prompt):
    """Content words of a prompt, used when no key points were written."""
    seen = []
    for w in words(prompt):
        s = stem(w)
        if len(w) > 3 and w.lower() not in STOP and s not in seen:
            seen.append(s)
    return seen


def copied_share(text, prompt, run=6):
    """Share of the answer that repeats runs of `run` words from the prompt."""
    a = [w.lower() for w in words(text)]
    b = [w.lower() for w in words(prompt)]
    if len(a) < run or len(b) < run:
        return 0.0
    grams = {tuple(b[i : i + run]) for i in range(len(b) - run + 1)}
    marked = set()
    for i in range(len(a) - run + 1):
        if tuple(a[i : i + run]) in grams:
            marked.update(range(i, i + run))
    return len(marked) / len(a)


def analyse(text, *, prompt="", key_points=None, spoken=False):
    """Every measurement the markers use, as plain numbers and short lists."""
    text = (text or "").strip()
    tokens = words(text)
    lower = [t.lower() for t in tokens]
    n = len(tokens)
    sentences = [s.strip() for s in SENTENCE.findall(text) if words(s)]
    paragraphs = [p for p in re.split(r"\n\s*\n|\n", text) if words(p)]
    content = [w for w in lower if w not in STOP and len(w) > 2]
    padded = f" {' '.join(lower)} "
    linkers = {
        kind: [x for x in options if f" {x} " in padded]
        for kind, options in LINKERS.items()
    }
    allowed = words(prompt)
    spelling = [] if spoken else misspelled(text, allowed)
    known = sum(1 for w in lower if w[0].isdigit() or is_word(w)) / n if n else 0
    top = Counter(content).most_common(1)
    cover, missing = coverage(text, key_points)
    if cover is None and prompt:
        # Prompt words are a rough guide only, so they are never shown as advice.
        cover, missing = coverage(text, topic_words(prompt)[:12])[0], []
    lengths = [len(words(s)) for s in sentences]
    overlap = []
    for a, b in zip(sentences, sentences[1:]):
        sa = {stem(w) for w in words(a) if w.lower() not in STOP}
        sb = {stem(w) for w in words(b)}
        refers = re.match(
            r"\s*(this|these|that|it|they|such|he|she|its|their)\b", b, re.I
        )
        overlap.append(1.0 if refers or sa & sb else 0.0)
    return {
        "text": text,
        "n": n,
        "sentences": len(sentences),
        "paragraphs": len(paragraphs),
        "mean_sentence": n / len(sentences) if sentences else 0,
        "sentence_lengths": lengths,
        "diversity": len(set(lower)) / (n**0.5) if n else 0,
        "unique_share": len(set(lower)) / n if n else 0,
        "long_share": sum(1 for w in tokens if len(w) >= 7) / n if n else 0,
        "academic_share": sum(1 for w in lower if stem(w) in ACADEMIC or w in ACADEMIC)
        / n
        if n
        else 0,
        "repeated": top[0] if top and top[0][1] >= 6 and top[0][1] / n > 0.05 else None,
        "linkers": linkers,
        "linker_count": sum(len(v) for v in linkers.values()),
        "linker_kinds": sum(1 for v in linkers.values() if v),
        "subordination": len(SUBORDINATE.findall(text)) / len(sentences)
        if sentences
        else 0,
        "spelling": spelling,
        "grammar": grammar_issues(text, spoken=spoken),
        "known_share": known,
        "coverage": cover if cover is not None else 0.6,
        "missing": missing,
        "copied": copied_share(text, prompt),
        "flow": sum(overlap) / len(overlap) if overlap else 0.0,
        "numbers": len(re.findall(r"\d", text)),
    }


def plausible(a):
    """0–1 guard against word salad: real words, enough variety, real sentences."""
    if a["n"] == 0:
        return 0.0
    variety = ramp(a["unique_share"] * min(1, (a["n"] / 60) ** 0.5), 0.05, 0.3)
    return clamp(min(ramp(a["known_share"], 0.5, 0.85), variety))


def lexical_quality(a):
    base = (
        0.40 * ramp(a["diversity"], 4.5, 10.0)
        + 0.30 * ramp(a["long_share"], 0.08, 0.27)
        + 0.30 * ramp(a["academic_share"], 0.0, 0.08)
    )
    penalty = 0.35 * ramp(len(a["spelling"]) / max(a["n"], 1) * 100, 0, 6)
    return clamp(base + 0.12 - penalty - (0.08 if a["repeated"] else 0))


def grammar_quality(a):
    per_100 = len(a["grammar"]) / max(a["n"], 1) * 100
    accuracy = 1 - ramp(per_100, 0, 6)
    complexity = ramp(a["subordination"], 0.1, 1.0)
    mean = a["mean_sentence"]
    shape = ramp(mean, 5, 12) * (1 - ramp(mean, 30, 50))
    return clamp(0.5 * accuracy + 0.3 * complexity + 0.2 * shape)


def coherence_quality(a, paragraphs_wanted):
    links = 0.6 * ramp(a["linker_count"], 0, 7) + 0.4 * ramp(a["linker_kinds"], 0, 4)
    paras = 1.0
    if paragraphs_wanted > 1:
        paras = ramp(a["paragraphs"], 0, paragraphs_wanted)
    return clamp(0.4 * links + 0.3 * paras + 0.3 * a["flow"])
