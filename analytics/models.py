from django.conf import settings
from django.db import models


class SkillState(models.Model):
    """What we currently believe about one student on one question type.

    Rebuilt from scored answers by `analytics.adaptive`; safe to delete.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="skills"
    )
    question_type = models.ForeignKey(
        "catalog.QuestionType", on_delete=models.CASCADE, related_name="skill_states"
    )
    exam = models.ForeignKey(
        "catalog.Exam", on_delete=models.CASCADE, related_name="skill_states"
    )
    mastery = models.FloatField(default=45, help_text="0–100 estimate.")
    evidence = models.FloatField(default=0, help_text="Weighted number of answers.")
    answers = models.PositiveIntegerField(default=0)
    streak = models.PositiveIntegerField(default=0, help_text="Good answers in a row.")
    last_score = models.FloatField(default=0)
    last_practised_at = models.DateTimeField(null=True, blank=True)
    due_at = models.DateTimeField(null=True, blank=True, help_text="Next review.")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "question_type"], name="uniq_skill_user_qtype"
            )
        ]
        indexes = [models.Index(fields=["user", "exam"])]

    def __str__(self):
        return f"{self.user} · {self.question_type.code}: {self.mastery:.0f}"


class LearnerProgress(models.Model):
    """The stage a student has reached for an exam. It never goes down."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="progress"
    )
    exam = models.ForeignKey("catalog.Exam", on_delete=models.CASCADE, related_name="+")
    stage = models.PositiveSmallIntegerField(default=0)
    reached_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "learner progress"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "exam"], name="uniq_progress_user_exam"
            )
        ]

    def __str__(self):
        return f"{self.user} · {self.exam.code}: stage {self.stage}"


class XpEvent(models.Model):
    """Points earned once per `key` (a test, a daily task or a new stage)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="xp_events"
    )
    exam = models.ForeignKey("catalog.Exam", on_delete=models.CASCADE, related_name="+")
    key = models.CharField(max_length=80)
    amount = models.PositiveIntegerField()
    label = models.CharField(max_length=120, blank=True)
    earned_on = models.DateField()

    class Meta:
        verbose_name = "XP event"
        constraints = [
            models.UniqueConstraint(fields=["user", "key"], name="uniq_xp_user_key")
        ]
        indexes = [models.Index(fields=["user", "exam", "earned_on"])]

    def __str__(self):
        return f"{self.user} +{self.amount} ({self.key})"


class DailyTask(models.Model):
    """One of the three things a student is asked to do on a given day."""

    class Kind(models.TextChoices):
        SECTION = "section", "Answers in one skill"
        TYPE = "type", "One question type"
        MOCK = "mock", "An assigned mock"
        PRODUCE = "produce", "A written or spoken answer"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="daily_tasks"
    )
    exam = models.ForeignKey("catalog.Exam", on_delete=models.CASCADE, related_name="+")
    day = models.DateField()
    position = models.PositiveSmallIntegerField()
    kind = models.CharField(max_length=10, choices=Kind.choices)
    section = models.CharField(max_length=10, blank=True)
    question_type = models.ForeignKey(
        "catalog.QuestionType", on_delete=models.CASCADE, null=True, related_name="+"
    )
    pack = models.ForeignKey(
        "catalog.MockPack", on_delete=models.CASCADE, null=True, related_name="+"
    )
    title = models.CharField(max_length=200)
    why = models.CharField(max_length=200, blank=True)
    target = models.PositiveSmallIntegerField(default=1)
    done = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["day", "position"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "exam", "day", "position"], name="uniq_task_slot"
            )
        ]

    def __str__(self):
        return f"{self.user} {self.day}: {self.title}"

    @property
    def complete(self):
        return self.done >= self.target


class SkillSnapshot(models.Model):
    """Skill per section at the end of a study day: the learning graph."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="snapshots"
    )
    exam = models.ForeignKey("catalog.Exam", on_delete=models.CASCADE, related_name="+")
    day = models.DateField()
    sections = models.JSONField(default=dict)

    class Meta:
        ordering = ["day"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "exam", "day"], name="uniq_snapshot_user_exam_day"
            )
        ]

    def __str__(self):
        return f"{self.user} {self.day}"
