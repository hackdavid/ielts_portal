"""Seats and invitations for an institute."""

from django.db import transaction

from .models import AccessInvite, Membership, Tenant

STUDENT = Membership.Role.STUDENT


class SeatLimitReached(Exception):
    pass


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
def invite(tenant, emails):
    """Invite students by email → number of new invitations."""
    tenant = Tenant.objects.select_for_update().get(pk=tenant.pk)
    known = {row.email: row for row in AccessInvite.objects.filter(tenant=tenant)}
    fresh = [e for e in emails if e not in known or not known[e].is_active]
    if tenant.seat_limit:
        free = tenant.seat_limit - seats_used(tenant)
        if len(fresh) > free:
            raise SeatLimitReached(
                f"You have {max(free, 0)} of {tenant.seat_limit} seats left and are "
                f"inviting {len(fresh)}. Remove a student or ask for more seats."
            )
    for email in fresh:
        row = known.get(email) or AccessInvite(tenant=tenant, email=email)
        row.is_active, row.role = True, STUDENT
        row.accepted_by, row.accepted_at = None, None
        row.save()  # the post_save signal adds students who already have an account
    return len(fresh)
