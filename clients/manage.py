"""The admin's own area: every client, onboarding, and entry to their dashboards."""

import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Max, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView, View

from accounts.permissions import AdminRequiredMixin
from accounts.services import apply_invitations, get_profile
from attempts.models import Attempt
from catalog.access import client_keys
from tenancy.models import AccessInvite, Membership, Tenant
from tenancy.services import CLIENT, STUDENT, default_client, invite, remove

from . import services
from .forms import ClientForm, OnboardForm, parse_emails

User = get_user_model()


def client_rows():
    week = timezone.now() - timedelta(days=7)
    joined = Q(memberships__is_active=True)
    rows = Tenant.objects.annotate(
        student_total=Count(
            "memberships", filter=joined & Q(memberships__role=STUDENT), distinct=True
        ),
        staff_total=Count(
            "memberships", filter=joined & Q(memberships__role=CLIENT), distinct=True
        ),
    ).order_by("-is_default", "name")
    usage = {
        r["tenant"]: r
        for r in Attempt.objects.filter(submitted_at__isnull=False)
        .values("tenant")
        .annotate(
            total=Count("id"),
            week=Count("id", filter=Q(submitted_at__gte=week)),
            last=Max("submitted_at"),
        )
    }
    for row in rows:
        row.usage = usage.get(row.pk, {"total": 0, "week": 0, "last": None})
    return rows


class OverviewView(AdminRequiredMixin, TemplateView):
    template_name = "manage/overview.html"

    def get_context_data(self, **kwargs):
        default_client()
        rows = list(client_rows())
        query = self.request.GET.get("q", "").strip()
        week = timezone.now() - timedelta(days=7)
        attempts = Attempt.objects.all()
        return super().get_context_data(
            clients=[
                r
                for r in rows
                if query.lower() in f"{r.name} {r.contact_email}".lower()
            ],
            query=query,
            client_count=sum(1 for r in rows if not r.is_default),
            student_count=sum(r.student_total for r in rows),
            direct_count=sum(r.student_total for r in rows if r.is_default),
            active_count=attempts.filter(started_at__gte=week)
            .values("user")
            .distinct()
            .count(),
            week_total=sum(r.usage["week"] for r in rows),
            failed=attempts.filter(status=Attempt.Status.FAILED).count(),
            activity=services.activity(attempts),
            **kwargs,
        )


def free_slug(name):
    base = slugify(name)[:40] or "client"
    slug, n = base, 2
    while Tenant.objects.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


class OnboardView(AdminRequiredMixin, TemplateView):
    template_name = "manage/onboard.html"

    def get_context_data(self, **kwargs):
        kwargs.setdefault(
            "form", OnboardForm(initial={"kind": Tenant.Kind.CONSULTANCY})
        )
        return super().get_context_data(
            can_make_login=settings.PASSWORD_LOGIN, **kwargs
        )

    def post(self, request):
        form = OnboardForm(request.POST, request.FILES)
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(form=form), status=400)
        data = form.cleaned_data
        with transaction.atomic():
            tenant = form.save(commit=False)
            tenant.slug = free_slug(tenant.name)
            tenant.save()
            services.set_premium(tenant, data["premium"])
            invite(tenant, data["admins"], CLIENT)
            invite(tenant, data["students"], STUDENT)
            login = None
            if settings.PASSWORD_LOGIN and data["make_login"]:
                login = make_login(tenant, data["admins"][0], data["contact_name"])
        request.session["new_client_login"] = login
        messages.success(request, f"{tenant.name} is ready.")
        return redirect("manage:client", tenant.pk)


def make_login(tenant, email, name):
    """A username and one-time-shown password, for sites without Google sign-in."""
    user = User.objects.filter(email__iexact=email).first()
    if user is not None:
        return None  # never reset the password of an existing account
    username, n = slugify(tenant.name)[:30] or "client", 2
    base = username
    while User.objects.filter(username=username).exists():
        username, n = f"{base}-{n}", n + 1
    password = secrets.token_urlsafe(9)
    user = User.objects.create_user(username=username, email=email, password=password)
    apply_invitations(user)  # uses the invitation made just before
    if name:
        profile = get_profile(user)
        profile.display_name = name
        profile.save(update_fields=["display_name", "updated_at"])
    return {"username": username, "password": password}


class ClientView(AdminRequiredMixin, TemplateView):
    template_name = "manage/client.html"

    def dispatch(self, request, *args, **kwargs):
        self.client_id = kwargs["pk"]
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        client = next((c for c in client_rows() if c.pk == self.client_id), None)
        if client is None:
            raise Http404
        kwargs.setdefault(
            "form",
            ClientForm(
                instance=client, initial={"premium": sorted(client_keys(client.pk))}
            ),
        )
        return super().get_context_data(
            client=client,
            staff=AccessInvite.objects.filter(
                tenant=client, role=CLIENT, is_active=True
            ).order_by("email"),
            members=Membership.objects.filter(
                tenant=client, role=CLIENT, is_active=True
            ).select_related("user__profile"),
            new_login=self.request.session.pop("new_client_login", None),
            login_url=self.request.build_absolute_uri("/accounts/login/"),
            **kwargs,
        )

    def post(self, request, pk):
        client = get_object_or_404(Tenant, pk=pk)
        action = request.POST.get("action")
        if action == "toggle":
            if client.is_default:
                messages.error(request, "The default client can't be paused.")
            else:
                client.is_active = not client.is_active
                client.save(update_fields=["is_active", "updated_at"])
                state = "active again" if client.is_active else "paused"
                messages.success(request, f"{client.name} is {state}.")
        elif action == "invite":
            try:
                emails = parse_emails(request.POST.get("emails"))
            except ValidationError as error:
                messages.error(request, error.messages[0])
            else:
                added = invite(client, emails, CLIENT) if emails else 0
                messages.success(request, f"Client admins invited: {added}.")
        elif action == "remove":
            raw = request.POST.get("invite", "")
            row = get_object_or_404(
                AccessInvite,
                pk=raw if raw.isdecimal() else 0,
                tenant=client,
                role=CLIENT,
            )
            remove(row)
            messages.success(request, f"{row.email} no longer has access.")
        else:
            form = ClientForm(request.POST, request.FILES, instance=client)
            if not form.is_valid():
                return self.render_to_response(
                    self.get_context_data(form=form), status=400
                )
            form.save()
            services.set_premium(client, form.cleaned_data["premium"])
            messages.success(request, "Saved.")
        return redirect("manage:client", pk)


@method_decorator(require_POST, name="dispatch")
class OpenClientView(AdminRequiredMixin, View):
    """Open a client's dashboard as the admin."""

    def post(self, request, pk):
        request.session["acting_client"] = get_object_or_404(Tenant, pk=pk).pk
        return redirect("clients:console")


@method_decorator(require_POST, name="dispatch")
class LeaveClientView(AdminRequiredMixin, View):
    def post(self, request):
        request.session.pop("acting_client", None)
        return redirect("manage:overview")
