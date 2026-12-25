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
