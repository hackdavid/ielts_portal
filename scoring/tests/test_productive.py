import io
import time
import wave

import numpy as np
from django.test import SimpleTestCase

from scoring import language, productive, speech
from scoring.defaults import IELTS, PTE

RATE = 16_000
ESSAY = """Many people now work from home, and this change has started a lively debate. In my opinion, the arrangement benefits most employees, although companies must manage it carefully.

On the one hand, working from home saves time and money. For example, my cousin in Lalitpur used to spend two hours a day in traffic, which left her exhausted. Since she began working at home, she has become more productive because she starts the day rested. As a result, her company has kept a skilled member of staff who was planning to resign.

On the other hand, teamwork can suffer when colleagues never meet. New employees, in particular, learn a great deal by watching others, and this is difficult through a screen. Furthermore, some people feel isolated, which affects both their health and their performance. However, these problems can be reduced if teams meet once or twice a week and managers speak to each person regularly.

In addition, not every job can be done remotely. Nurses, drivers and builders have no such choice, so governments should not assume that this trend will solve urban congestion on its own.

In conclusion, I believe that a flexible system, where employees share their week between home and office, offers the strongest benefits. It protects cooperation while giving workers more control over their lives, and it encourages companies to judge results instead of hours."""
TASK2 = {
    "prompt": "Some people believe that working from home benefits both employees "
    "and companies, while others think it harms teamwork and productivity.",
    "min_words": 250,
}


def voice(seconds, *, pace=4.5, pauses=(), level=0.4, hz=140, melody=0.12):
    """A synthetic voice: a buzzy tone with one loudness bump per syllable."""
    t = np.arange(int(seconds * RATE)) / RATE
    pitch = hz * (1 + melody * np.sin(2 * np.pi * 0.7 * t))
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    tone = sum(np.sin(k * phase) / k for k in range(1, 8))
    shape = 0.08 + 0.92 * np.clip(np.sin(np.pi * pace * t), 0, 1) ** 2
    shape = 0.08 + 0.92 * np.abs(np.sin(np.pi * pace * t)) ** 2
    x = level * 0.5 * tone * shape
    for start, end in pauses:
        x[int(start * RATE) : int(end * RATE)] = 0
    return x + np.random.default_rng(1).normal(0, 0.0005, len(x))


def wav(x, rate=RATE):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


class SpeechTests(SimpleTestCase):
    def test_counts_syllables_pauses_and_time(self):
        m = speech.analyse(wav(voice(12, pauses=[(4, 5.5), (8, 8.6)])))
        self.assertTrue(m["ok"])
        self.assertEqual((m["pauses"], m["long_pauses"]), (2, 1))
        self.assertAlmostEqual(m["articulation_rate"], 4.5, delta=0.7)
        self.assertAlmostEqual(m["speech_sec"], 9.9, delta=0.6)

    def test_silence_noise_and_junk_are_not_speech(self):
        silent = np.zeros(RATE * 5)
        noise = np.random.default_rng(2).normal(0, 0.1, RATE * 5)
        self.assertEqual(speech.analyse(wav(silent))["reason"], "silent")
        self.assertFalse(speech.analyse(wav(noise))["ok"])
        self.assertEqual(speech.analyse(b"not audio at all")["reason"], "unreadable")
        self.assertEqual(speech.analyse(b"")["reason"], "unreadable")

    def test_sample_rate_does_not_change_the_result(self):
        x = voice(8)
        up = np.interp(np.arange(0, len(x), 1 / 3), np.arange(len(x)), x)
        a, b = speech.analyse(wav(x)), speech.analyse(wav(up, RATE * 3))
        self.assertAlmostEqual(a["speech_rate"], b["speech_rate"], delta=0.4)

    def test_two_minutes_is_fast(self):
        data = wav(voice(120))
        start = time.perf_counter()
        speech.analyse(data)
        self.assertLess(time.perf_counter() - start, 2)


class SpeakingScoreTests(SimpleTestCase):
    TEXT = "Community forests cover many of the middle hills of Nepal today."

    def pte(self, metrics, transcript="", meta=None, key=None, stem=None):
        return productive.score_speaking(
            stem or {"record_sec": 40},
            meta or {},
            key or {},
            metrics,
            transcript,
            PTE,
            False,
        )

    def test_read_aloud_rewards_the_right_words(self):
        m, meta = speech.analyse(wav(voice(4.5))), {"reference_text": self.TEXT}
        full = self.pte(m, self.TEXT.lower(), meta)
        half = self.pte(m, "community forests cover many of", meta)
        wrong = self.pte(m, "I like football and music very much indeed", meta)
        self.assertGreater(full["scaled"], half["scaled"])
        self.assertGreater(half["scaled"], wrong["scaled"])
        self.assertLess(wrong["scaled"], 25)
        self.assertEqual(full["traits"]["content"], 5.0)

    def test_without_transcript_nothing_is_invented(self):
        m = speech.analyse(wav(voice(30)))
        described = self.pte(m, meta={"key_points": ["tea", "friday"]})
        self.assertNotIn("content", described["traits"])
        self.assertEqual(described["not_assessed"], ["content"])
        short = self.pte(m, key={"spoken": ["library"]})
        self.assertTrue(short["excluded"])

    def test_short_answer(self):
        m, key = speech.analyse(wav(voice(1.5))), {"spoken": ["ice"]}
        self.assertEqual(self.pte(m, "It's ice.", key=key)["raw"], 1)
        self.assertEqual(self.pte(m, "rice", key=key)["raw"], 0)

    def test_no_recording_silence_and_unreadable(self):
        self.assertEqual(self.pte(None)["raw"], 0)
        self.assertEqual(self.pte({"ok": False, "reason": "silent"})["raw"], 0)
        broken = self.pte({"ok": False, "reason": "unreadable"})
        self.assertTrue(broken["excluded"])

    def test_ielts_steady_speech_beats_halting_speech(self):
        stem = {"talk_sec": 60}
        good = speech.analyse(wav(voice(50)))
        gaps = [(i, i + 2) for i in range(2, 48, 5)]
        poor = speech.analyse(wav(voice(50, pace=2.2, pauses=gaps, melody=0.01)))
        a = productive.score_speaking(stem, {}, {}, good, "", IELTS, True)
        b = productive.score_speaking(stem, {}, {}, poor, "", IELTS, True)
        self.assertGreater(a["band"], b["band"])
        self.assertEqual(
            a["not_assessed"], ["Lexical Resource", "Grammatical Range & Accuracy"]
        )


class WritingScoreTests(SimpleTestCase):
    def ielts(self, text, stem=TASK2, meta=None):
        return productive.score_writing(stem, meta or {}, text, IELTS, True)

    def test_quality_order(self):
        weak = (
            "I think work from home is good. People is happy. It is good for the "
            "goverment. he go to office is not good. Many problem is there. "
        ) * 4
        good, poor = self.ielts(ESSAY), self.ielts(weak)
        self.assertGreaterEqual(good["band"], 6.5)
        self.assertLessEqual(poor["band"], 5)
        self.assertEqual(self.ielts(ESSAY), good)

    def test_junk_scores_low(self):
        for text in ("word " * 260, "asdf qwer zxcv " * 90, TASK2["prompt"] * 8):
            with self.subTest(text[:20]):
                self.assertLessEqual(self.ielts(text)["band"], 4.5)
        self.assertEqual(self.ielts("")["band"], 0)

    def test_short_answer_is_capped(self):
        short = self.ielts(ESSAY[:600])
        self.assertLess(short["band"], self.ielts(ESSAY)["band"])
        self.assertIn("under_length", short["flags"])

    def test_pte_form_rules(self):
        stem = {"prompt": "x", "min_words": 5, "max_words": 75, "one_sentence": True}
        meta = {"key_points": ["forest|forests", "local", "increase|increased"]}
        one = "Local groups now manage the forests, so tree cover has increased."
        ok = productive.score_writing(stem, meta, one, PTE, False)
        two = productive.score_writing(stem, meta, one + " It is good.", PTE, False)
        self.assertGreater(ok["scaled"], 60)
        self.assertEqual(two["raw"], 0)

    def test_feedback_is_specific(self):
        found = [
            f["message"]
            for f in language.grammar_issues("People is happy. He go home.")
        ]
        self.assertEqual(len(found), 2)
        self.assertEqual(
            language.misspelled("We should organise the enviroment"), ["enviroment"]
        )

    def test_good_english_raises_no_false_alarms(self):
        self.assertEqual(language.grammar_issues(ESSAY), [])
        self.assertEqual(language.misspelled(ESSAY), [])
