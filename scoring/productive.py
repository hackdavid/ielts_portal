"""Rule-based markers for Writing and Speaking.

Each marker turns measurements (`language.analyse`, `speech.analyse`) into the
exam's criteria and explains every mark with evidence from the answer. Criteria
that cannot be measured (for example vocabulary in a recording with no
transcript) are left out and listed in `not_assessed`; they are never guessed.
"""

import re

from . import language as lang
from . import speech
from .engines import _result, snap_half, words
from .language import clamp, ramp

SCORER = "rules"
MAX_BAND = 8.5  # counts and rules cannot tell a 9 from an 8.5


def _band(quality):
    return snap_half(min(MAX_BAND, 2.5 + 6.0 * clamp(quality)))


def _note(trait, good, text):
    return {"trait": trait, "good": bool(good), "text": text}


def _finish(
    traits, weights, cfg, ielts, flags, feedback, metrics, *, missing=(), **extra
):
    common = {
        "scorer": SCORER,
        "traits": traits,
        "flags": flags,
        "feedback": feedback,
        "metrics": metrics,
        "not_assessed": list(missing),
        **extra,
    }
    details = common.pop("details", [])
    scorer = common.pop("scorer")
    if ielts:
        values = list(traits.values())
        band = snap_half(sum(values) / len(values)) if values else 0.0
        return _result(band, 9, details, scorer=scorer, band=band, **common)
    total = sum(weights.values())
    used = sum(weights[t] for t in traits)
    share = sum(weights[t] * traits[t] for t in traits) / (5 * used) if used else 0.0
    if common.pop("zero", False):
        share = 0.0
    return _result(
        round(5 * total * share, 2), 5 * total, details, scorer=scorer, **common
    )


def _zero(names, ielts):
    return {n: 0.0 for n in names}


# ---------------------------------------------------------------- Writing


def _writing_feedback(a, stem, names, ielts):
    task, flow, vocab, gram = names
    low, high = stem.get("min_words") or 0, stem.get("max_words")
    out = []
    if low and a["n"] < low:
        out.append(
            _note(
                task,
                False,
                f"You wrote {a['n']} words; the task asks for at least {low}.",
            )
        )
    elif high and a["n"] > high:
        out.append(
            _note(task, False, f"You wrote {a['n']} words; the limit is {high}.")
        )
    if a["missing"] and a["coverage"] < 0.85:
        out.append(
            _note(
                task, False, "Ideas you could add: " + ", ".join(a["missing"][:4]) + "."
            )
        )
    elif a["coverage"] >= 0.85:
        out.append(_note(task, True, "You covered the main points of the task."))
    if a["copied"] > 0.15:
        out.append(
            _note(
                task,
                False,
                "Part of your answer repeats the question. Rephrase it in your own words.",
            )
        )
    if ielts and not a["linkers"]["example"] and (low or 0) >= 250:
        out.append(
            _note(
                task,
                False,
                "No example found. Support each main idea with “for example …”.",
            )
        )
    if a["paragraphs"] < 3 and a["n"] > 120:
        out.append(
            _note(
                flow,
                False,
                f"Your answer has {a['paragraphs']} paragraph{'s' if a['paragraphs'] != 1 else ''}. Use separate paragraphs for the introduction, each main idea and the conclusion.",
            )
        )
    kinds = [k for k, v in a["linkers"].items() if v]
    if a["linker_count"] >= 5 and len(kinds) >= 3:
        out.append(
            _note(
                flow,
                True,
                f"Good range of linking words ({a['linker_count']} different ones).",
            )
        )
    elif a["n"] > 100:
        out.append(
            _note(
                flow,
                False,
                "Link ideas more clearly, for example with “however”, “as a result” or “in addition”.",
            )
        )
    if a["repeated"]:
        word, count = a["repeated"]
        out.append(
            _note(vocab, False, f"You used “{word}” {count} times. Try a synonym.")
        )
    if a["academic_share"] >= 0.05:
        out.append(_note(vocab, True, "Good use of less common, topic-specific words."))
    if a["spelling"]:
        fixes = []
        for w in a["spelling"][:6]:
            better = lang.suggestion(w)
            fixes.append(f"{w} → {better}" if better else w)
        out.append(_note(vocab, False, "Check the spelling: " + ", ".join(fixes) + "."))
    for issue in a["grammar"][:5]:
        out.append(_note(gram, False, issue["message"]))
    if not a["grammar"] and a["n"] > 40:
        out.append(_note(gram, True, "No common grammar mistakes found."))
    if a["n"] > 80 and a["subordination"] < 0.3:
        out.append(
            _note(
                gram,
                False,
                "Most sentences are simple. Combine some with “although”, “which” or “because”.",
            )
        )
    return out


def _writing_metrics(a):
    return {
        "Words": a["n"],
        "Sentences": a["sentences"],
        "Paragraphs": a["paragraphs"],
        "Different words": f"{round(a['unique_share'] * 100)}%",
        "Linking words": a["linker_count"],
        "Spelling to check": len(a["spelling"]),
        "Grammar to check": len(a["grammar"]),
    }


def _pte_form(a, stem):
    """2 = full, 1 = partly, 0 = outside the accepted range (scores nothing)."""
    n, low, high = a["n"], stem.get("min_words") or 0, stem.get("max_words") or 10**6
    if stem.get("one_sentence"):
        return 2 if low <= n <= high and a["sentences"] == 1 else 0
    if low <= n <= high:
        return 2
    return 1 if low * 0.6 <= n <= high * 1.27 else 0


def score_writing(stem, meta, text, cfg, ielts):
    names = cfg["writing_traits"]
    prompt = stem.get("prompt") or ""
    if not words(text):
        weights = {} if ielts else names
        return _finish(
            _zero(names, ielts), weights, cfg, ielts, ["empty"], [], {}, words=0
        )
    a = lang.analyse(text, prompt=prompt, key_points=meta.get("key_points"))
    guard = lang.plausible(a)
    low = stem.get("min_words") or (150 if ielts else 50)
    length = clamp(a["n"] / low)
    flags = ["under_length"] if a["n"] < low else []
    if guard < 0.6:
        flags.append("not_enough_english")
    own_words = 1 - ramp(a["copied"], 0.15, 0.6)
    lexical, grammar = lang.lexical_quality(a), lang.grammar_quality(a)
    if ielts:
        specific = 0.5 * bool(
            a["linkers"]["example"] or a["numbers"] >= 4
        ) + 0.5 * bool(a["linkers"]["summary"])
        task = (0.65 * a["coverage"] + 0.35 * specific) * own_words
        flow = lang.coherence_quality(a, 4 if low >= 250 else 3)
        # Short answers show less language, so every criterion is held back.
        scale = guard * (0.2 + 0.8 * length)
        traits = dict(
            zip(names, (_band(q * scale) for q in (task, flow, lexical, grammar)))
        )
        if length < 0.9:
            traits[names[0]] = min(traits[names[0]], 5.5)
        return _finish(
            traits, {}, cfg, ielts, flags,
            _writing_feedback(a, stem, names, True), _writing_metrics(a), words=a["n"],
        )  # fmt: skip
    form = _pte_form(a, stem)
    content = a["coverage"] * own_words * guard
    if meta.get("key_points") and len(meta["key_points"]) >= 6:
        content = clamp(content * 1.15)  # nobody mentions every detail
    spelling = max(0.0, 1 - 0.25 * len(a["spelling"]))
    quality = {
        "content": content,
        "form": form / 2,
        "grammar": grammar * guard,
        "vocabulary": clamp(lexical + 0.15) * guard,
        "spelling": spelling * guard,
    }
    traits = {n: round(5 * clamp(quality[n]), 1) for n in names if n in quality}
    zero = form == 0 or content < 0.12
    if form < 2:
        flags.append("form_out_of_range")
    feedback = _writing_feedback(
        a, stem, ("content", "content", "vocabulary", "grammar"), False
    )
    if form == 0:
        reason = (
            "one sentence of the right length"
            if stem.get("one_sentence")
            else "the word limits"
        )
        feedback.insert(
            0,
            _note(
                "form",
                False,
                f"The answer must respect {reason}, so this item scores zero, as in the real test.",
            ),
        )
    return _finish(
        traits,
        names,
        cfg,
        ielts,
        flags,
        feedback,
        _writing_metrics(a),
        words=a["n"],
        zero=zero,
    )


# --------------------------------------------------------------- Speaking


def _fluency(m, expected_sec):
    """0–1 from pace, pausing and how much of the time was used."""
    rate = m["speech_rate"]
    pace = ramp(rate, 1.2, 3.0) if rate < 4.9 else 1 - ramp(rate, 5.6, 7.5)
    flow = 1 - ramp(m["pause_share"], 0.18, 0.55)
    minutes = max(m["seconds"] / 60, 0.25)
    stops = 1 - ramp(m["long_pauses"] / minutes, 1, 9)
    used = clamp(m["speech_sec"] / expected_sec) if expected_sec else 1.0
    return clamp(0.4 * pace + 0.35 * flow + 0.25 * stops) * (0.35 + 0.65 * used)


def _clarity(m, accuracy=None):
    """Clear, varied delivery; word accuracy too when a transcript exists."""
    melody = ramp(m["pitch_range"], 0.6, 2.2)
    signal = ramp(m["snr_db"], 8, 22) * (0.8 if m["clipped"] else 1)
    steady = 1 - ramp(abs(m["articulation_rate"] - 4.4), 1.0, 3.0)
    sound = 0.4 * melody + 0.25 * signal + 0.35 * steady
    if accuracy is None:
        return min(sound, 0.85)
    return 0.4 * sound + 0.6 * accuracy


def _expected_seconds(stem, meta):
    if meta.get("reference_text"):
        return speech.count_syllables(meta["reference_text"]) / 5.5
    limit = stem.get("talk_sec") or stem.get("record_sec")
    if limit:
        return limit * (0.6 if limit > 60 else 0.65)
    return max(20, 12 * len(stem.get("questions") or []))


def align(reference, spoken):
    """Word-by-word comparison → (hits, extra words, [(word, said?)])."""
    ref = [w.lower() for w in words(reference)]
    hyp = [w.lower() for w in words(spoken)]
    table = [[0] * (len(hyp) + 1) for _ in range(len(ref) + 1)]
    for i in range(len(ref) - 1, -1, -1):
        for j in range(len(hyp) - 1, -1, -1):
            table[i][j] = (
                table[i + 1][j + 1] + 1
                if ref[i] == hyp[j]
                else max(table[i + 1][j], table[i][j + 1])
            )
    said, i, j = [], 0, 0
    while i < len(ref) and j < len(hyp):
        if ref[i] == hyp[j]:
            said.append((ref[i], True))
            i, j = i + 1, j + 1
        elif table[i + 1][j] >= table[i][j + 1]:
            said.append((ref[i], False))
            i += 1
        else:
            j += 1
    said += [(w, False) for w in ref[i:]]
    return table[0][0], max(0, len(hyp) - table[0][0]), said


def _speech_feedback(m, names, expected):
    fluency, clarity = names
    out = []
    if m["speech_rate"] < 2.4:
        out.append(
            _note(
                fluency,
                False,
                f"Your pace was slow ({m['speech_rate']} syllables a second). Aim for about 3 to 5.",
            )
        )
    elif m["speech_rate"] > 5.8:
        out.append(
            _note(
                fluency,
                False,
                f"You spoke very fast ({m['speech_rate']} syllables a second). Slow down and pause at punctuation.",
            )
        )
    else:
        out.append(
            _note(
                fluency, True, f"Natural pace ({m['speech_rate']} syllables a second)."
            )
        )
    if m["long_pauses"]:
        out.append(
            _note(
                fluency,
                False,
                f"{m['long_pauses']} pause{'s' if m['long_pauses'] != 1 else ''} of more than a second. Keep going, even if a word is not perfect.",
            )
        )
    if expected and m["speech_sec"] < 0.7 * expected:
        out.append(
            _note(
                fluency,
                False,
                f"You spoke for {round(m['speech_sec'])} seconds. Use more of the time available.",
            )
        )
    if m["start_delay"] > 3:
        out.append(
            _note(
                fluency,
                False,
                f"You started after {round(m['start_delay'])} seconds. Begin sooner; the real test stops recording after three seconds of silence.",
            )
        )
    if m["pitch_range"] < 1.2:
        out.append(
            _note(
                clarity,
                False,
                "Your voice stayed on one note. Stress the important words.",
            )
        )
    elif m["pitch_range"] >= 2:
        out.append(_note(clarity, True, "Good variation in your voice."))
    if m["snr_db"] < 14:
        out.append(
            _note(
                clarity,
                False,
                "There was a lot of background noise. Use a headset or a quieter room.",
            )
        )
    if m["clipped"]:
        out.append(
            _note(
                clarity,
                False,
                "The recording was too loud and distorted. Move back from the microphone.",
            )
        )
    return out


def _speech_metrics(m):
    return {
        "Speaking time": f"{m['speech_sec']} s",
        "Pace": f"{m['speech_rate']} syllables/s",
        "Pauses": m["pauses"],
        "Long pauses": m["long_pauses"],
        "Voice variation": f"{m['pitch_range']} semitones",
    }


PROBLEMS = {
    "silent": "No speech was heard. Check that the right microphone is selected.",
    "noise": "The recording contains noise but no clear speech.",
    "too_short": "The recording is too short to mark.",
    "unreadable": "This recording's format could not be analysed. Record again in Chrome, Edge, Firefox or Safari.",
}


def score_speaking(stem, meta, key, metrics, transcript, cfg, ielts):
    """`metrics` comes from speech.analyse; `transcript` may be empty."""
    names = cfg["speaking_traits"]
    weights = {} if ielts else names
    transcript = (transcript or "").strip()
    if metrics is None:
        return _finish(
            _zero(names, ielts), weights, cfg, ielts, ["no_recording"], [], {}
        )
    first = list(names)[0]
    if not metrics.get("ok"):
        reason = metrics.get("reason", "silent")
        note = [_note(first, False, PROBLEMS[reason])]
        if reason == "unreadable":
            # A technical problem is not the student's fault: leave it unmarked.
            return _finish(
                {},
                weights,
                cfg,
                ielts,
                ["audio_unreadable"],
                note,
                {},
                missing=names,
                excluded=True,
            )
        return _finish(
            _zero(names, ielts), weights, cfg, ielts, ["no_speech"], note, {}
        )
    expected = _expected_seconds(stem, meta)
    fluency = _fluency(metrics, expected)
    shown = {**_speech_metrics(metrics)}
    if ielts:
        return _ielts_speaking(
            stem, meta, metrics, transcript, cfg, fluency, expected, shown
        )
    if key.get("spoken"):
        return _short_answer(key["spoken"], transcript, weights, cfg, shown)
    feedback = _speech_feedback(metrics, ("oral_fluency", "pronunciation"), expected)
    reference, flags, details, missing = meta.get("reference_text"), [], [], []
    accuracy = content = None
    if reference:
        if transcript:
            hits, extra, said = align(reference, transcript)
            accuracy = hits / max(len(said), 1)
            content = clamp((hits - 0.5 * extra) / max(len(said), 1))
            lost = [w for w, ok in said if not ok]
            if lost:
                feedback.append(
                    _note(
                        "content",
                        False,
                        "Words we did not hear clearly: " + ", ".join(lost[:8]) + ".",
                    )
                )
            else:
                feedback.append(_note("content", True, "Every word was heard."))
        else:
            ratio = metrics["syllables"] / max(speech.count_syllables(reference), 1)
            content = min(ramp(ratio, 0.1, 0.8), 1 - ramp(ratio, 1.5, 2.6), 0.8)
            flags.append("content_estimated")
            feedback.append(
                _note(
                    "content",
                    content > 0.6,
                    f"You spoke about {min(150, round(ratio * 100))}% of the expected length. Individual words were not checked.",
                )
            )
    elif transcript:
        cover, lost = lang.coverage(transcript, meta.get("key_points"))
        a = lang.analyse(transcript, spoken=True)
        enough = clamp(a["n"] / max(20, expected * 1.4))
        content = (cover if cover is not None else 0.6) * enough * lang.plausible(a)
        content = clamp(content * 1.2)
        if lost and content < 0.9:
            feedback.append(
                _note(
                    "content",
                    False,
                    "Points you could mention: " + ", ".join(lost[:4]) + ".",
                )
            )
    else:
        missing.append("content")
        flags.append("content_not_checked")
    if content is not None and content < 0.08:
        fluency = clamp(fluency) * 0.2  # PTE: no relevant content, no credit
    quality = {
        "content": content,
        "oral_fluency": fluency,
        "pronunciation": _clarity(metrics, accuracy),
    }
    if content is not None:  # reading a few words well is not a fluent answer
        quality["pronunciation"] *= 0.4 + 0.6 * clamp(content * 1.4)
        quality["oral_fluency"] *= 0.4 + 0.6 * clamp(content * 1.4)
    traits = {
        n: round(5 * clamp(q), 1)
        for n, q in quality.items()
        if q is not None and n in names
    }
    return _finish(
        traits, weights, cfg, ielts, flags, feedback, shown, missing=missing,
        transcript=transcript, details=details,
    )  # fmt: skip


def _short_answer(answers, transcript, weights, cfg, shown):
    if not transcript:
        note = [
            _note(
                "content",
                False,
                "The word you said could not be checked without speech-to-text, so this item is not counted.",
            )
        ]
        return _finish(
            {},
            weights,
            cfg,
            False,
            ["content_not_checked"],
            note,
            shown,
            missing=["content"],
            excluded=True,
        )
    said = f" {' '.join(w.lower() for w in words(transcript))} "
    ok = any(f" {' '.join(words(a.lower()))} " in said for a in answers)
    row = {
        "label": "Answer",
        "given": transcript,
        "expected": answers[0],
        "correct": ok,
    }
    return _result(
        1 if ok else 0, 1, [row], scorer=SCORER, traits={}, flags=[], feedback=[],
        metrics=shown, not_assessed=[], transcript=transcript,
    )  # fmt: skip


def _ielts_speaking(stem, meta, m, transcript, cfg, fluency, expected, shown):
    names = list(cfg["speaking_traits"])
    fc, lr, gra, pron = names
    feedback = _speech_feedback(m, (fc, pron), expected)
    share = clamp(m["speech_sec"] / expected)
    used = 0.2 + 0.8 * share
    # A few fluent seconds are not a fluent long answer.
    fluency *= (0.15 + 0.85 * share) / (0.35 + 0.65 * share)
    traits, flags, missing = {}, [], []
    if transcript:
        prompt = " ".join(stem.get("questions") or [])
        a = lang.analyse(
            transcript, prompt=prompt, key_points=meta.get("key_points"), spoken=True
        )
        guard = lang.plausible(a) * used
        links = ramp(a["linker_count"], 0, 6)
        traits[fc] = _band((0.75 * fluency + 0.25 * links) * max(guard, 0.3))
        traits[lr] = _band(clamp(lang.lexical_quality(a) + 0.12) * guard)
        traits[gra] = _band(
            lang.grammar_quality(
                {
                    **a,
                    "mean_sentence": 12,
                    "subordination": min(
                        1, a["linker_count"] / 6 + a["subordination"] / 8
                    ),
                }
            )
            * guard
        )
        shown["Words"] = a["n"]
        for issue in a["grammar"][:4]:
            feedback.append(_note(gra, False, issue["message"]))
        if a["repeated"]:
            feedback.append(
                _note(
                    lr,
                    False,
                    f"You used “{a['repeated'][0]}” {a['repeated'][1]} times. Try a synonym.",
                )
            )
        if a["missing"] and a["coverage"] < 0.6:
            feedback.append(
                _note(
                    fc,
                    False,
                    "You could also talk about: " + ", ".join(a["missing"][:3]) + ".",
                )
            )
    else:
        traits[fc] = _band(fluency)
        missing, flags = [lr, gra], ["content_not_checked"]
    traits[pron] = _band(_clarity(m) * (0.3 + 0.7 * share))
    traits = {n: traits[n] for n in names if n in traits}
    return _finish(
        traits,
        {},
        cfg,
        True,
        flags,
        feedback,
        shown,
        missing=missing,
        transcript=transcript,
    )


def clean_transcript(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()[:6000]
