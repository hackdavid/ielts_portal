from django.conf import settings
from django.db import models
from django.db.models.functions import Lower

from core.models import TimeStampedModel

DEFAULT_SLUG = "admin-client"


class Tenant(TimeStampedModel):
    """A client: a consultancy, school or other organisation with its own students.

    One client is the default. Students who sign up on the website without an
    invitation belong to it, and the platform admin runs it.
    """

    class Kind(models.TextChoices):
        CONSULTANCY = "consultancy", "Education consultancy"
        SCHOOL = "school", "School or college"
        INSTITUTE = "institute", "Language institute"
        TEACHER = "teacher", "Independent teacher"
        COMPANY = "company", "Company"
        OTHER = "other", "Other"

    class MockAccess(models.TextChoices):
        ALL = "all", "Every mock the client has"
        ASSIGNED = "assigned", "Only mocks assigned to the student"

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    logo = models.FileField(upload_to="tenants/logos/", null=True, blank=True)
    primary_color = models.CharField(max_length=7, default="#5b4cf0")
    custom_domain = models.CharField(max_length=255, null=True, blank=True, unique=True)
    feature_flags = models.JSONField(default=dict, blank=True)
    seat_limit = models.PositiveIntegerField(null=True, blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.OTHER)
    contact_name = models.CharField(max_length=150, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)
    is_default = models.BooleanField(
        default=False,
        editable=False,
        help_text="Holds students who joined from the website.",
    )
    mock_access = models.CharField(
        max_length=10, choices=MockAccess.choices, default=MockAccess.ALL
    )

    class Meta:
        verbose_name = "client"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["is_default"],
                condition=models.Q(is_default=True),
                name="uniq_default_client",
            )
        ]

    def __str__(self):
        return self.name


class Membership(TimeStampedModel):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        ORG = "org", "Client"

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="memberships",
        verbose_name="client",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    is_active = models.BooleanField(default=True)
    invited_at = models.DateTimeField(null=True, blank=True)
    joined_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "user"], name="uniq_membership_tenant_user"
            ),
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_active=True),
                name="uniq_active_membership_user",
                violation_error_message="This person is already active in another "
                "client. Deactivate that membership first.",
            ),
        ]
        indexes = [models.Index(fields=["tenant", "role"])]

    def __str__(self):
        return f"{self.user} @ {self.tenant} ({self.role})"


class AccessInvite(TimeStampedModel):
    """Email granted access to an org by a super admin; applied on Google sign-in."""

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="invites",
        verbose_name="client",
    )
    email = models.EmailField()
    role = models.CharField(
        max_length=20, choices=Membership.Role.choices, default=Membership.Role.STUDENT
    )
    is_active = models.BooleanField(default=True)
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                "tenant", Lower("email"), name="uniq_invite_tenant_email"
            )
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.email} → {self.tenant} ({self.role})"
