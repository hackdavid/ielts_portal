from django.contrib import messages
from django.db.models import Count, Max, Q
from django.shortcuts import get_object_or_404, redirect
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView, View

from accounts.permissions import OrgRequiredMixin
from accounts.services import get_profile
from analytics.views import student_insights
from attempts.models import Attempt, FeedbackNote
from catalog.models import Exam, MockPack, PortalSettings
from core.files import ranged_response
from plans.models import Entitlement
from scoring import presentation
from tenancy.models import AccessInvite, Membership, Tenant
from tenancy.services import SeatLimitReached, invite, seats_used

from .forms import InviteForm


class OrgMixin(OrgRequiredMixin):
    def get_tenant(self):
        return Tenant.objects.get(pk=self.request.auth_context["tenant_id"])


def student_members(tenant):
    """Students of one institute. Counts cover only work done in that institute."""
    own = Q(user__attempts__tenant=tenant)
    return (
        Membership.objects.filter(
            tenant=tenant, is_active=True, role=Membership.Role.STUDENT
        )
        .select_related("user__profile__primary_exam")
        .annotate(
            attempt_count=Count("user__attempts", filter=own, distinct=True),
            scored_count=Count(
                "user__attempts",
                filter=own & Q(user__attempts__status=Attempt.Status.SCORED),
                distinct=True,
            ),
            last_active=Max("user__attempts__started_at", filter=own),
        )
        .order_by("user__email")
    )


def pending_invites(tenant):
    return AccessInvite.objects.filter(
        tenant=tenant, is_active=True, accepted_at__isnull=True
    ).order_by("email")


def recent_scored(tenant, limit):
    return (
        Attempt.objects.filter(tenant=tenant, status=Attempt.Status.SCORED)
        .select_related("user__profile", "exam", "pack", "score_breakdown")
        .order_by("-submitted_at")[:limit]
    )


class ConsoleView(OrgMixin, TemplateView):
    template_name = "institute/console.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tenant = self.get_tenant()
        students = list(student_members(tenant))
        members = (
            Membership.objects.filter(tenant=tenant, is_active=True)
            .select_related("user__profile")
            .order_by("role", "user__email")
        )
        context.update(
            tenant=tenant,
            members=members,
            students=students[:6],
            student_count=len(students),
            active_count=sum(1 for s in students if s.attempt_count),
            scored_total=sum(s.scored_count for s in students),
            pending_invites=pending_invites(tenant),
            recent=recent_scored(tenant, 6),
        )
        return context


class StudentsView(OrgMixin, TemplateView):
    template_name = "institute/students.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tenant = self.get_tenant()
        students = student_members(tenant)
        query = self.request.GET.get("q", "").strip()
        if query:
            students = students.filter(
                Q(user__email__icontains=query)
                | Q(user__profile__display_name__icontains=query)
            )
        context.update(tenant=tenant, students=students, query=query)
        return context


class StudentDetailView(OrgMixin, TemplateView):
    template_name = "institute/student_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tenant = self.get_tenant()
        member = get_object_or_404(
            student_members(tenant), user_id=self.kwargs["user_id"]
        )
        attempts = (
            member.user.attempts.filter(tenant=tenant)
            .select_related("exam", "pack", "score_breakdown")
            .order_by("-started_at")[:50]
        )
        profile = get_profile(member.user)
        exam = profile.primary_exam or (attempts[0].exam if attempts else None)
        exam = exam or Exam.objects.filter(is_active=True).first()
        context.update(student_insights(member.user, profile, exam))
        context.update(tenant=tenant, member=member, attempts=attempts)
        return context


class AttemptView(OrgMixin, TemplateView):
    """Teacher's read-only view of one student's answers, with feedback."""

    template_name = "attempts/review.html"

    def get_attempt(self):
        tenant = self.get_tenant()
        return get_object_or_404(
            Attempt.objects.select_related("exam", "pack", "user__profile"),
            pk=self.kwargs["pk"],
            tenant=tenant,
            status=Attempt.Status.SCORED,
            user__in=student_members(tenant).values("user_id"),
        )

    def get_context_data(self, **kwargs):
        attempt = self.get_attempt()
        items = presentation.review_items(attempt, "institute:recording")
        return super().get_context_data(
            attempt=attempt,
            items=items,
            staff_view=True,
            read_aloud=PortalSettings.load().read_aloud,
            notes=attempt.feedback_notes.select_related("author__profile"),
            **kwargs,
        )

    def post(self, request, *args, **kwargs):
        attempt, body = self.get_attempt(), request.POST.get("body", "").strip()
        if body:
            FeedbackNote.objects.create(
                attempt=attempt, author=request.user, body=body[:4000]
            )
            messages.success(request, "Feedback sent to the student.")
        return redirect("institute:attempt", attempt.pk)


class RecordingView(AttemptView):
    def get(self, request, *args, **kwargs):
        item = get_object_or_404(
            self.get_attempt().items.select_related("audio"),
            order=kwargs["order"],
            audio__isnull=False,
        )
        return ranged_response(request, item.audio.file, item.audio.content_type)


class AccessView(OrgMixin, TemplateView):
    template_name = "institute/access.html"

    def get_context_data(self, **kwargs):
        tenant = self.get_tenant()
        keys = set(
            Entitlement.objects.filter(tenant=tenant).values_list("key", flat=True)
        )
        packs = [
            p
            for p in MockPack.objects.filter(is_active=True, is_free=False)
            .filter(Q(tenant=None) | Q(tenant=tenant))
            .select_related("exam")
            .order_by("exam__name", "title")
        ]
        for pack in packs:
            pack.open = "unlimited" in keys or f"pack:{pack.pk}" in keys
        kwargs.setdefault("form", InviteForm())
        return super().get_context_data(
            tenant=tenant,
            org_members=Membership.objects.filter(
                tenant=tenant, is_active=True, role=Membership.Role.ORG
            ).select_related("user__profile"),
            invites=AccessInvite.objects.filter(tenant=tenant, is_active=True).order_by(
                "accepted_at", "email"
            ),
            seats_used=seats_used(tenant),
            packs=packs,
            **kwargs,
        )

    def post(self, request, *args, **kwargs):
        form = InviteForm(request.POST)
        if form.is_valid():
            try:
                added = invite(self.get_tenant(), form.cleaned_data["emails"])
            except SeatLimitReached as error:
                form.add_error("emails", str(error))
            else:
                messages.success(
                    request, f"Invited {added} student{'' if added == 1 else 's'}."
                )
                return redirect("institute:access")
        return self.render_to_response(self.get_context_data(form=form), status=400)


@method_decorator(require_POST, name="dispatch")
class RevokeView(OrgMixin, View):
    """Withdraw a student's access. Their past work is kept."""

    def post(self, request, pk):
        row = get_object_or_404(
            AccessInvite,
            pk=pk,
            tenant=self.get_tenant(),
            role=Membership.Role.STUDENT,
            is_active=True,
        )
        row.is_active = False
        row.save(update_fields=["is_active", "updated_at"])
        Membership.objects.filter(
            tenant=row.tenant, user__email__iexact=row.email, role=row.role
        ).update(is_active=False)
        messages.success(request, f"Access removed for {row.email}.")
        return redirect("institute:access")
