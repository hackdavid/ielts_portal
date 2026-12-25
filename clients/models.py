from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class MockAssignment(TimeStampedModel):
    """A mock a client gives to one student, or to all of its students."""

    tenant = models.ForeignKey(
        "tenancy.Tenant",
        on_delete=models.CASCADE,
        related_name="assignments",
        verbose_name="client",
    )
    pack = models.ForeignKey(
        "catalog.MockPack", on_delete=models.CASCADE, related_name="assignments"
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="mock_assignments",
        help_text="Empty = every student of the client, including later ones.",
    )
    due_on = models.DateField(null=True, blank=True)
    note = models.CharField(max_length=300, blank=True)
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="+",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "pack", "student"],
                condition=Q(student__isnull=False),
                name="uniq_assignment_student",
            ),
            models.UniqueConstraint(
                fields=["tenant", "pack"],
                condition=Q(student__isnull=True),
                name="uniq_assignment_everyone",
            ),
        ]

    def __str__(self):
        return f"{self.pack} → {self.student or 'everyone'} ({self.tenant})"


LEVEL = [MinValueValidator(1), MaxValueValidator(5)]


class PracticeRule(TimeStampedModel):
    """What a client lets its students practise: the default, or one student's own."""

    tenant = models.ForeignKey(
        "tenancy.Tenant",
        on_delete=models.CASCADE,
        related_name="practice_rules",
        verbose_name="client",
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="practice_rules",
        help_text="Empty = the client's default for all students.",
    )
    min_level = models.PositiveSmallIntegerField(default=1, validators=LEVEL)
    max_level = models.PositiveSmallIntegerField(default=5, validators=LEVEL)
    counts = models.JSONField(
        default=dict,
        blank=True,
        help_text='Question sets per skill in a session, e.g. {"reading": 3}. '
        "Empty = decided by time.",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "student"],
                condition=Q(student__isnull=False),
                name="uniq_practice_rule_student",
            ),
            models.UniqueConstraint(
                fields=["tenant"],
                condition=Q(student__isnull=True),
                name="uniq_practice_rule_default",
            ),
        ]

    def __str__(self):
        return f"{self.tenant}: {self.student or 'default'}"

    @property
    def limits_level(self):
        return (self.min_level, self.max_level) != (1, 5)


def rule_for(user, tenant_id):
    """The student's own rule, else the client default, else None."""
    if not tenant_id:
        return None
    rules = PracticeRule.objects.filter(tenant_id=tenant_id).filter(
        Q(student=user) | Q(student=None)
    )
    return min(rules, key=lambda r: r.student_id is None, default=None)
