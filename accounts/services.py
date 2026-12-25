import logging

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from tenancy.models import AccessInvite, Membership, Tenant
from tenancy.services import default_client, has_free_seat, join

from .firebase import FirebaseAuthError
from .models import Role, User, UserProfile

logger = logging.getLogger(__name__)


def get_profile(user):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


@transaction.atomic
def user_from_claims(claims, email):
    """Find the user for a verified Google identity, linking or creating as needed."""
    uid = claims["uid"]
    user = User.objects.select_for_update().filter(firebase_uid=uid).first()
    if user is None:
        existing = User.objects.select_for_update().filter(email__iexact=email).first()
        if existing is not None and existing.firebase_uid:
            raise FirebaseAuthError("This email is linked to a different account.")
        if existing is not None:
            user = existing
            user.firebase_uid = uid
            user.save(update_fields=["firebase_uid"])
        else:
            user = User(username=uid[:150], email=email, firebase_uid=uid)
            user.set_unusable_password()
            user.save()
    if not user.is_active:
        raise FirebaseAuthError("This account is disabled.")
    apply_invitations(user)

    profile = get_profile(user)
    updates = []
    if not profile.display_name and claims.get("name"):
        profile.display_name = claims["name"][:150]
        updates.append("display_name")
    picture = claims.get("picture") or ""
    if picture and picture != profile.avatar_url:
        profile.avatar_url = picture[:500]
        updates.append("avatar_url")
    if updates:
        profile.save(update_fields=[*updates, "updated_at"])
    return user


def apply_invitations(user):
    """Join the client that invited this email address.

    A student has one client, so only the newest open invitation is used, and an
    invitation from a second client never moves a student who already has one.
    """
    if not user.email:
        return
    invites = AccessInvite.objects.filter(email__iexact=user.email, is_active=True)
    current = (
        Membership.objects.filter(user=user, is_active=True)
        .exclude(tenant__is_default=True)
        .first()
    )
    # Client-side roles first ("org" sorts before "student"), then the newest.
    for row in invites.select_related("tenant").order_by("role", "-updated_at"):
        if current and (current.tenant_id, current.role) == (row.tenant_id, row.role):
            _accept(row, user)
            return
        if current and row.role == Membership.Role.STUDENT:
            logger.info("User %s already belongs to a client", user.pk)
            return
        if row.role == Membership.Role.STUDENT and not has_free_seat(row.tenant):
            logger.warning("No free seat in %s for user %s", row.tenant, user.pk)
            continue
        join(user, row.tenant, row.role)
        _accept(row, user)
        return


def _accept(row, user):
    if row.accepted_by_id is None:
        row.accepted_by, row.accepted_at = user, timezone.now()
        row.save(update_fields=["accepted_by", "accepted_at", "updated_at"])


def _context(role, tenant=None):
    return {
        "role": role,
        "tenant_id": tenant.pk if tenant else None,
        "tenant_name": tenant.name if tenant else "",
        "is_default": bool(tenant and tenant.is_default),
        "paused": bool(tenant and not tenant.is_active),
        "color": tenant.primary_color if tenant and not tenant.is_default else "",
        "logo": tenant.logo.name if tenant and tenant.logo else "",
        "acting": False,
    }


def resolve_auth_context(user, acting_client=None):
    """Role + client for a signed-in user, always computed from the database.

    Admins have no client of their own; `acting_client` is the one whose dashboard
    they opened from the admin area.
    """
    if user.is_superuser:
        tenant = Tenant.objects.filter(pk=acting_client).first()
        return {**_context(Role.SUPER_ADMIN, tenant), "acting": bool(tenant)}
    membership = (
        Membership.objects.filter(user=user, is_active=True)
        .select_related("tenant")
        .order_by("role", "-joined_at")
        .first()
    )
    if membership is None:
        membership = join(user, default_client(), Membership.Role.STUDENT)
    role = Role.ORG if membership.role == Membership.Role.ORG else Role.STUDENT
    return _context(role, membership.tenant)


def sync_auth_context(request):
    """Refresh role/org in the session and keep UserProfile.role_primary in step."""
    context = resolve_auth_context(request.user, request.session.get("acting_client"))
    if request.session.get("auth_context") != context:
        request.session["auth_context"] = context
        profile = get_profile(request.user)
        if profile.role_primary != context["role"]:
            profile.role_primary = context["role"]
            profile.save(update_fields=["role_primary", "updated_at"])
    request.auth_context = context
    return context


def home_url_for(user, context=None):
    """Role-aware landing page after sign-in."""
    context = context or resolve_auth_context(user)
    if context["role"] == Role.SUPER_ADMIN:
        return reverse("manage:overview")
    if context["role"] == Role.ORG:
        return reverse("clients:console")
    if get_profile(user).onboarded_at is None:
        return reverse("accounts:onboarding")
    return reverse("analytics:dashboard")
