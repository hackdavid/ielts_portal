"""Clients, seats and invitations. A student belongs to exactly one client."""

from django.db import transaction
from django.utils import timezone

from .models import DEFAULT_SLUG, AccessInvite, Membership, Tenant

STUDENT, CLIENT = Membership.Role.STUDENT, Membership.Role.ORG


class SeatLimitReached(Exception):
    pass


def default_client():
    """The platform's own client, created on first use."""
    tenant = Tenant.objects.filter(is_default=True).first()
    if tenant is None:
        tenant, _ = Tenant.objects.update_or_create(
            slug=DEFAULT_SLUG,
            defaults={"is_default": True, "is_active": True},
            create_defaults={
                "name": "IELTS Portal",
                "is_default": True,
                "kind": Tenant.Kind.OTHER,
            },
        )
    return tenant


@transaction.atomic
def join(user, tenant, role):
    """Make `tenant` the user's client. Earlier work stays with the earlier client."""
    now = timezone.now()
    Membership.objects.filter(user=user, is_active=True).exclude(tenant=tenant).update(
        is_active=False, updated_at=now
    )
    membership, created = Membership.objects.get_or_create(
        tenant=tenant, user=user, defaults={"role": role, "joined_at": now}
    )
    if not created and (not membership.is_active or membership.role != role):
        if not membership.is_active:
            membership.joined_at = now
        membership.role, membership.is_active = role, True
        membership.save()
    return membership


def seats_used(tenant):
    """Joined students plus invitations that are still waiting."""
    joined = Membership.objects.filter(tenant=tenant, is_active=True, role=STUDENT)
    waiting = AccessInvite.objects.filter(
        tenant=tenant, is_active=True, role=STUDENT, accepted_at__isnull=True
    )
    return joined.count() + waiting.count()


def has_free_seat(tenant):
    """Checked again when a student first signs in (the limit may have dropped)."""
    if not tenant.seat_limit:
        return True
    joined = Membership.objects.filter(tenant=tenant, is_active=True, role=STUDENT)
    return joined.count() < tenant.seat_limit


@transaction.atomic
def invite(tenant, emails, role=STUDENT):
    """Invite people by email → number of new invitations."""
    tenant = Tenant.objects.select_for_update().get(pk=tenant.pk)
    known = {row.email: row for row in AccessInvite.objects.filter(tenant=tenant)}
    fresh = [
        e
        for e in emails
        if e not in known or not known[e].is_active or known[e].role != role
    ]
    if tenant.seat_limit and role == STUDENT:
        free = tenant.seat_limit - seats_used(tenant)
        if len(fresh) > free:
            raise SeatLimitReached(
                f"You have {max(free, 0)} of {tenant.seat_limit} seats left and are "
                f"inviting {len(fresh)}. Remove a student or ask for more seats."
            )
    for email in fresh:
        row = known.get(email) or AccessInvite(tenant=tenant, email=email)
        row.is_active, row.role = True, role
        row.accepted_by, row.accepted_at = None, None
        row.save()  # the post_save signal adds people who already have an account
    return len(fresh)


@transaction.atomic
def remove(invite_row):
    """Withdraw access. The person becomes a direct student; their work is kept."""
    invite_row.is_active = False
    invite_row.save(update_fields=["is_active", "updated_at"])
    Membership.objects.filter(
        tenant=invite_row.tenant,
        user__email__iexact=invite_row.email,
        role=invite_row.role,
    ).update(is_active=False)
