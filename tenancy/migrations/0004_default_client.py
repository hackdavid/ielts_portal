"""Create the default client and give every existing user and attempt a client."""

from django.db import migrations
from django.db.models import F
from django.utils import timezone


def forwards(apps, schema_editor):
    Tenant = apps.get_model("tenancy", "Tenant")
    Membership = apps.get_model("tenancy", "Membership")
    User = apps.get_model("accounts", "User")
    Attempt = apps.get_model("attempts", "Attempt")
    Tenant.objects.filter(primary_color="#0F766E").update(primary_color="#5b4cf0")
    default, _ = Tenant.objects.update_or_create(
        slug="admin-client",
        defaults={"is_default": True, "is_active": True},
        create_defaults={"name": "IELTS Portal", "is_default": True},
    )
    # A student now has one client: keep the newest, and staff roles first.
    seen = set()
    rows = Membership.objects.filter(is_active=True).order_by(
        "role", F("joined_at").desc(nulls_last=True), "-pk"
    )
    for row in rows:
        if row.user_id in seen:
            row.is_active = False
            row.save(update_fields=["is_active"])
        seen.add(row.user_id)
    now = timezone.now()
    for user in User.objects.filter(is_superuser=False).exclude(pk__in=seen):
        Membership.objects.update_or_create(
            tenant=default,
            user=user,
            defaults={"role": "student", "is_active": True, "joined_at": now},
        )
    Attempt.objects.filter(tenant=None, user__is_superuser=False).update(tenant=default)


class Migration(migrations.Migration):
    dependencies = [
        ("tenancy", "0003_alter_tenant_options_tenant_contact_email_and_more"),
        ("accounts", "0006_alter_userprofile_role_primary"),
        ("attempts", "0004_alter_attempt_mode_alter_questionexposure_last_mode"),
    ]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
