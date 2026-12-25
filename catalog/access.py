"""Who can see and open what. Every catalogue query goes through this module."""

from django.db.models import Q
from django.utils import timezone

from plans.models import Entitlement


def _context(request):
    return getattr(request, "auth_context", None) or {}


def tenant_id_for(request):
    return _context(request).get("tenant_id")


def visible(queryset, request):
    """Active platform content plus content made by the user's own client."""
    scope = Q(tenant__isnull=True)
    if tenant_id := tenant_id_for(request):
        scope |= Q(tenant_id=tenant_id)
    return queryset.filter(scope, is_active=True)


def assignments_for(request):
    """This student's assignments, keyed by mock (their own beats 'everyone')."""
    if not hasattr(request, "_assignments"):
        from clients.models import MockAssignment

        rows = MockAssignment.objects.filter(
            Q(student=request.user) | Q(student=None), tenant_id=tenant_id_for(request)
        ).select_related("pack__exam")
        found = {}
        for row in sorted(rows, key=lambda r: r.student_id is not None):
            found[row.pack_id] = row
        request._assignments = found if tenant_id_for(request) else {}
    return request._assignments


def visible_packs(queryset, request):
    """Mocks a student may see.

    A client's own mocks appear once they are assigned. Platform mocks appear too,
    unless the client chose to show assigned mocks only.
    """
    from accounts.models import Role
    from tenancy.models import Tenant

    queryset = visible(queryset, request)
    if _context(request).get("role") != Role.STUDENT:
        return queryset
    assigned = Q(pk__in=list(assignments_for(request)))
    only = Tenant.objects.filter(
        pk=tenant_id_for(request), mock_access=Tenant.MockAccess.ASSIGNED
    ).exists()
    return queryset.filter(assigned if only else assigned | Q(tenant=None))


def practice_rule(request):
    """The client's practice rule for this student, or None."""
    if not hasattr(request, "_practice_rule"):
        from clients.models import rule_for

        request._practice_rule = rule_for(request.user, tenant_id_for(request))
    return request._practice_rule


def practice_questions(queryset, request):
    """Questions a student may practise, within the level range set by the client."""
    from catalog.models import Question

    queryset = visible(queryset, request).filter(pool__in=Question.PRACTICE_POOLS)
    rule = practice_rule(request)
    if rule and rule.limits_level:
        queryset = queryset.filter(difficulty__range=(rule.min_level, rule.max_level))
    if rule and rule.counts:
        off = [code for code, n in rule.counts.items() if not n]
        queryset = queryset.exclude(question_type__section__in=off)
    return queryset


def client_keys(tenant_id):
    live = Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
    rows = Entitlement.objects.filter(live, tenant_id=tenant_id, user=None)
    return set(rows.values_list("key", flat=True))


def entitlement_keys(request):
    owner = Q(user=request.user)
    if tenant_id := tenant_id_for(request):
        owner |= Q(tenant_id=tenant_id, user=None)
    live = Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
    return set(Entitlement.objects.filter(owner, live).values_list("key", flat=True))


def is_open(pack, keys, tenant_id):
    return bool(
        pack.is_free
        or (pack.tenant_id and pack.tenant_id == tenant_id)
        or "unlimited" in keys
        or f"pack:{pack.pk}" in keys
    )


def mark_locked(request, packs):
    """Set `pack.locked` and `pack.assignment` on each pack; returns the list."""
    packs = list(packs)
    keys, tenant_id = entitlement_keys(request), tenant_id_for(request)
    assigned = assignments_for(request)
    for pack in packs:
        pack.assignment = assigned.get(pack.pk)
        pack.locked = not (request.user.is_superuser or is_open(pack, keys, tenant_id))
    return packs
