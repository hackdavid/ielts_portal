from collections import Counter

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView, View

from accounts.permissions import OrgRequiredMixin
from accounts.services import get_profile
from analytics import levels
from analytics.views import student_insights
from attempts.models import Attempt, FeedbackNote
from catalog.models import Exam, MockPack, PortalSettings, Question, Section
from core.files import ranged_response
from scoring import presentation
from tenancy.models import AccessInvite, Membership, Tenant
from tenancy.services import SeatLimitReached, invite, remove, seats_used

from . import builder, services
from .forms import (
    AssignForm,
    ClientSettingsForm,
    InviteForm,
    MockBuilderForm,
    PracticeRuleForm,
)
from .models import MockAssignment, PracticeRule
from .services import student_members

LABELS = dict(Section.choices)
SKILLS = ["listening", "reading", "writing", "speaking"]


class OrgMixin(OrgRequiredMixin):
    """Every query in this file starts from `self.tenant`, never from a URL alone."""

    @property
    def tenant(self):
        if not hasattr(self, "_tenant"):
            self._tenant = Tenant.objects.get(pk=self.request.auth_context["tenant_id"])
        return self._tenant

    def get_tenant(self):
        return self.tenant

    def get_context_data(self, **kwargs):
        return super().get_context_data(tenant=self.tenant, **kwargs)

    def student(self, user_id):
        return get_object_or_404(student_members(self.tenant), user_id=user_id)


class ConsoleView(OrgMixin, TemplateView):
    template_name = "clients/console.html"

    def get_context_data(self, **kwargs):
        members = list(student_members(self.tenant))
        rows = services.progress_rows(self.tenant, members=members)
        attempts = Attempt.objects.filter(tenant=self.tenant)
        recent = list(
            attempts.filter(
                status=Attempt.Status.SCORED, user__in=[m.user_id for m in members]
            )
            .select_related("user__profile", "exam", "pack", "score_breakdown")
            .order_by("-submitted_at")[:6]
        )
        states = Counter(r["state"] for r in rows)
        return super().get_context_data(
            student_count=len(members),
            active_count=sum(1 for m in members if m.week_count),
            week_total=sum(m.week_count for m in members),
            states=states,
            assigned_total=len(rows),
            attention=services.attention(members, rows)[:6],
            activity=services.activity(attempts),
            recent=recent,
            pending=AccessInvite.objects.filter(
                tenant=self.tenant,
                is_active=True,
                accepted_at=None,
                role=Membership.Role.STUDENT,
            ).count(),
            **kwargs,
        )


class StudentsView(OrgMixin, TemplateView):
    template_name = "clients/students.html"

    def get_context_data(self, **kwargs):
        students = student_members(self.tenant)
        query = self.request.GET.get("q", "").strip()
        if query:
            students = students.filter(
                Q(user__email__icontains=query)
                | Q(user__profile__display_name__icontains=query)
            )
        page = Paginator(students, 50).get_page(self.request.GET.get("page"))
        levels.attach(page.object_list)
        return super().get_context_data(
            students=page, page_obj=page, query=query, **kwargs
        )


class StudentDetailView(OrgMixin, TemplateView):
    template_name = "clients/student_detail.html"

    def get_context_data(self, **kwargs):
        member = self.student(self.kwargs["user_id"])
        attempts = list(
            member.user.attempts.filter(tenant=self.tenant)
            .select_related("exam", "pack", "score_breakdown")
            .order_by("-started_at")[:50]
        )
        profile = get_profile(member.user)
        exam = profile.primary_exam or (attempts[0].exam if attempts else None)
        exam = exam or Exam.objects.filter(is_active=True).first()
        kwargs.update(student_insights(member.user, profile, exam))
        own = PracticeRule.objects.filter(
            tenant=self.tenant, student=member.user
        ).first()
        default = PracticeRule.objects.filter(tenant=self.tenant, student=None).first()
        kwargs.setdefault("rule_form", None)
        return super().get_context_data(
            member=member,
            attempts=attempts,
            journey=levels.journey(member.user, exam),
            assignments=services.progress_rows(self.tenant, student=member.user),
            packs=services.available_packs(self.tenant),
            rule=own or default or PracticeRule(),
            own_rule=own,
            skills=[(s, LABELS[s]) for s in SKILLS],
            today=timezone.localdate(),
            **{k: v for k, v in kwargs.items() if k != "today"},
        )


@method_decorator(require_POST, name="dispatch")
class RuleView(OrgMixin, View):
    """Save or clear a practice rule: one student's, or the client's default."""

    def post(self, request, user_id=None):
        student = self.student(user_id).user if user_id else None
        back = (
            reverse("clients:student_detail", args=[user_id]) + "#practice"
            if user_id
            else reverse("clients:settings") + "#practice"
        )
        if "clear" in request.POST:
            PracticeRule.objects.filter(tenant=self.tenant, student=student).delete()
            messages.success(request, "Practice settings reset.")
            return redirect(back)
        form = PracticeRuleForm(request.POST)
        if form.is_valid():
            form.save(self.tenant, student)
            messages.success(
                request, "Practice settings saved. They apply to the next session."
            )
        else:
            error = next(iter(form.errors.values()))[0]
            messages.error(request, f"Not saved. {error}")
        return redirect(back)


class AttemptView(OrgMixin, TemplateView):
    """Read-only view of one student's answers, with feedback."""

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
        items = presentation.review_items(attempt, "clients:recording")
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
        return redirect("clients:attempt", attempt.pk)


class RecordingView(AttemptView):
    def get(self, request, *args, **kwargs):
        item = get_object_or_404(
            self.get_attempt().items.select_related("audio"),
            order=kwargs["order"],
            audio__isnull=False,
        )
        return ranged_response(request, item.audio.file, item.audio.content_type)


class MocksView(OrgMixin, TemplateView):
    template_name = "clients/mocks.html"

    def get_context_data(self, **kwargs):
        packs = services.available_packs(self.tenant)
        given = Counter(
            MockAssignment.objects.filter(tenant=self.tenant).values_list(
                "pack_id", flat=True
            )
        )
        for pack in packs:
            pack.given = given.get(pack.pk, 0)
            pack.minutes = round(pack.total_seconds / 60)
            pack.sets = len(pack.items.all())
        return super().get_context_data(
            own=[p for p in packs if p.tenant_id],
            platform=[p for p in packs if not p.tenant_id],
            **kwargs,
        )


class MockBuildView(OrgMixin, TemplateView):
    template_name = "clients/mock_build.html"

    def get_context_data(self, **kwargs):
        exams = list(
            Exam.objects.filter(is_active=True).prefetch_related("section_timings")
        )
        kwargs.setdefault("form", MockBuilderForm(initial={"exam": exams[0].pk}))
        form = kwargs["form"]
        rows = [
            {
                "code": s,
                "label": LABELS[s],
                "questions": form[f"{s}_questions"],
                "minutes": form[f"{s}_minutes"],
                "level": form[f"{s}_level"],
            }
            for s in SKILLS
        ]
        return super().get_context_data(
            exams=exams,
            rows=rows,
            data={
                "available": builder.availability(self.tenant, exams),
                "standard": {
                    e.pk: {
                        t.section: round(t.duration_sec / 60)
                        for t in e.section_timings.all()
                    }
                    for e in exams
                },
                "order": {e.pk: builder.sections_of(e) for e in exams},
            },
            **kwargs,
        )

    def post(self, request):
        form = MockBuilderForm(request.POST)
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(form=form), status=400)
        data = form.cleaned_data
        pack = builder.create(self.tenant, data["exam"], data["title"], data["plan"])
        if not pack.items.exists():
            pack.delete()
            form.add_error(None, "No questions match. Try “Mixed”.")
            return self.render_to_response(self.get_context_data(form=form), status=400)
        messages.success(request, "Mock created. Check the questions, then assign it.")
        return redirect("clients:mock", pack.pk)


class MockView(OrgMixin, TemplateView):
    """One mock: its questions, who has it, and how they did."""

    template_name = "clients/mock.html"

    def get_pack(self):
        for pack in services.available_packs(self.tenant):
            if pack.pk == self.kwargs["pk"]:
                return pack
        raise Http404

    def get_context_data(self, **kwargs):
        pack = self.get_pack()
        editable = pack.tenant_id == self.tenant.pk
        items = list(
            pack.items.select_related("question__question_type", "question__audio")
        )
        wanted = {r["section"]: r for r in pack.structure or [] if "questions" in r}
        plan = pack.section_plan()
        for row in plan:
            rows = [i for i in items if i.section_code == row["section"]]
            row.update(
                label=LABELS[row["section"]],
                minutes=round(row["duration_sec"] / 60),
                items=rows,
                questions=sum(builder.size(i.question) for i in rows),
                wanted=(wanted.get(row["section"]) or {}).get("questions"),
            )
        members = list(student_members(self.tenant))
        rows = services.progress_rows(self.tenant, pack=pack, members=members)
        kwargs.setdefault("assign_error", "")
        return super().get_context_data(
            pack=pack,
            editable=editable,
            started=editable and pack.attempts.exists(),
            plan=plan,
            total=sum(r["minutes"] for r in plan),
            members=members,
            rows=rows,
            has_ids={r["user"].pk for r in rows},
            everyone=MockAssignment.objects.filter(
                tenant=self.tenant, pack=pack, student=None
            ).first(),
            sections=[(s, LABELS[s]) for s in builder.sections_of(pack.exam)],
            today=timezone.localdate(),
            **kwargs,
        )


@method_decorator(require_POST, name="dispatch")
class MockEditView(MockView):
    """Changes to a mock the client made itself."""

    def post(self, request, pk):
        pack = get_object_or_404(MockPack, pk=pk, tenant=self.tenant, is_active=True)
        action = getattr(self, f"do_{request.POST.get('action', '')}", None)
        if action is None:
            messages.error(request, "Nothing was changed.")
        elif action(request, pack) == "gone":
            return redirect("clients:mocks")
        return redirect(reverse("clients:mock", args=[pk]) + "#questions")

    def item(self, request, pack):
        raw = request.POST.get("item", "")
        return get_object_or_404(pack.items, pk=raw if raw.isdecimal() else 0)

    def do_swap(self, request, pack):
        if builder.swap(self.item(request, pack)):
            messages.success(request, "Question replaced.")
        else:
            messages.info(request, "There is no other question of that type.")

    def do_remove(self, request, pack):
        if pack.items.count() == 1:
            messages.error(request, "A mock needs at least one question.")
            return
        self.item(request, pack).delete()
        messages.success(request, "Question removed.")

    def do_add(self, request, pack):
        section = request.POST.get("section")
        level = request.POST.get("level", "any")
        if section not in builder.sections_of(pack.exam) or level not in builder.LEVELS:
            messages.error(request, "Choose a skill and a difficulty.")
            return
        _, low, high = builder.LEVELS[level]
        used = Counter(pack.items.values_list("question__question_type", flat=True))
        options = builder.spare(pack, section).filter(difficulty__range=(low, high))
        best = min(
            options, key=lambda q: (used[q.question_type_id], q.title), default=None
        )
        if best is None:
            messages.info(request, "No unused question fits. Try another difficulty.")
            return
        builder.add(pack, best)
        messages.success(request, f"Added: {best.question_type.name}.")

    def do_details(self, request, pack):
        title = request.POST.get("title", "").strip()[:200]
        times = {}
        for section in pack.sections.all():
            raw = request.POST.get(f"minutes_{section.section}", "")
            if not raw.isdecimal() or not 1 <= int(raw) <= 300:
                messages.error(request, "Times must be whole minutes from 1 to 300.")
                return
            times[section.pk] = int(raw) * 60
        if not title:
            messages.error(request, "Give the mock a name.")
            return
        with transaction.atomic():
            pack.title = title
            pack.save(update_fields=["title", "updated_at"])
            for key, seconds in times.items():
                pack.sections.filter(pk=key).update(duration_sec=seconds)
        messages.success(request, "Saved. Tests already in progress keep their time.")

    def do_delete(self, request, pack):
        pack.assignments.all().delete()
        pack.is_active = False  # results of finished attempts stay readable
        pack.save(update_fields=["is_active", "updated_at"])
        messages.success(request, f"“{pack.title}” was deleted.")
        return "gone"


@method_decorator(require_POST, name="dispatch")
class AssignView(OrgMixin, View):
    """Give mocks to students. Students and mocks are checked against the client."""

    def post(self, request):
        members = {m.user_id: m.user for m in student_members(self.tenant)}
        open_ids = [p.pk for p in services.available_packs(self.tenant)]
        form = AssignForm(
            request.POST,
            students=members,
            packs=MockPack.objects.filter(pk__in=open_ids),
        )
        back = request.POST.get("next", "")
        target = back if back.startswith("/client/") else reverse("clients:mocks")
        if not form.is_valid():
            messages.error(request, "Not assigned. Check the students and the date.")
            return redirect(target)
        data = form.cleaned_data
        students = [members[int(pk)] for pk in data["students"]]
        if not data["packs"] or not (data["everyone"] or students):
            messages.error(request, "Choose at least one mock and one student.")
            return redirect(target)
        services.assign(
            self.tenant,
            data["packs"],
            students,
            everyone=data["everyone"],
            by=request.user,
            due_on=data["due_on"],
            note=data["note"],
        )
        who = f"{len(students)} student{'' if len(students) == 1 else 's'}"
        who = "every student" if data["everyone"] else who
        messages.success(request, f"Assigned to {who}.")
        return redirect(target)


@method_decorator(require_POST, name="dispatch")
class UnassignView(OrgMixin, View):
    def post(self, request, pk):
        get_object_or_404(MockAssignment, pk=pk, tenant=self.tenant).delete()
        messages.success(request, "Assignment removed. Finished results are kept.")
        back = request.POST.get("next", "")
        return redirect(back if back.startswith("/client/") else "clients:mocks")


class QuestionView(OrgMixin, TemplateView):
    """Preview one question as the student sees it, with its answers."""

    template_name = "clients/question.html"

    def get_context_data(self, **kwargs):
        question = get_object_or_404(
            Question.objects.filter(
                Q(tenant=None) | Q(tenant=self.tenant),
                pk=self.kwargs["pk"],
                pack_items__pack__in=[
                    p.pk for p in services.available_packs(self.tenant)
                ],
            )
            .select_related("question_type", "audio", "exam")
            .distinct()
        )
        return super().get_context_data(
            q=question, preview=presentation.question_preview(question), **kwargs
        )


class ResultsView(OrgMixin, TemplateView):
    template_name = "clients/results.html"

    def rows(self):
        get = self.request.GET
        rows = (
            Attempt.objects.filter(
                tenant=self.tenant,
                submitted_at__isnull=False,
                user__in=student_members(self.tenant).values("user_id"),
            )
            .select_related("user__profile", "exam", "pack", "score_breakdown")
            .order_by("-submitted_at")
        )
        if q := get.get("q", "").strip():
            rows = rows.filter(
                Q(user__email__icontains=q)
                | Q(user__profile__display_name__icontains=q)
            )
        if get.get("exam"):
            rows = rows.filter(exam__slug=get["exam"])
        if get.get("type") in ("full_mock", "section", "question", "adaptive"):
            rows = rows.filter(mode=get["type"])
        return rows

    def get(self, request, *args, **kwargs):
        if request.GET.get("format") == "csv":
            response = HttpResponse(content_type="text/csv; charset=utf-8")
            name = f"{slugify(self.tenant.name) or 'client'}-results.csv"
            response["Content-Disposition"] = f'attachment; filename="{name}"'
            response.write("\ufeff")  # lets Excel read names in any script
            services.write_results(response, self.rows()[:20_000])
            return response
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        page = Paginator(self.rows(), 25).get_page(self.request.GET.get("page"))
        query = self.request.GET.copy()
        query.pop("page", None)
        return super().get_context_data(
            page_obj=page,
            exams=Exam.objects.filter(is_active=True),
            query=query.urlencode(),
            **kwargs,
        )


class AccessView(OrgMixin, TemplateView):
    template_name = "clients/access.html"

    def get_context_data(self, **kwargs):
        kwargs.setdefault("form", InviteForm())
        return super().get_context_data(
            org_members=Membership.objects.filter(
                tenant=self.tenant, is_active=True, role=Membership.Role.ORG
            ).select_related("user__profile"),
            invites=AccessInvite.objects.filter(
                tenant=self.tenant, is_active=True
            ).order_by("accepted_at", "email"),
            seats_used=seats_used(self.tenant),
            **kwargs,
        )

    def post(self, request, *args, **kwargs):
        form = InviteForm(request.POST)
        if form.is_valid():
            try:
                added = invite(self.tenant, form.cleaned_data["emails"])
            except SeatLimitReached as error:
                form.add_error("emails", str(error))
            else:
                messages.success(
                    request, f"Invited {added} student{'' if added == 1 else 's'}."
                )
                return redirect("clients:access")
        return self.render_to_response(self.get_context_data(form=form), status=400)


@method_decorator(require_POST, name="dispatch")
class RevokeView(OrgMixin, View):
    """Withdraw a student's access. Their past work is kept."""

    def post(self, request, pk):
        row = get_object_or_404(
            AccessInvite,
            pk=pk,
            tenant=self.tenant,
            role=Membership.Role.STUDENT,
            is_active=True,
        )
        remove(row)
        messages.success(request, f"Access removed for {row.email}.")
        return redirect("clients:access")


class SettingsView(OrgMixin, TemplateView):
    template_name = "clients/settings.html"

    def get_context_data(self, **kwargs):
        kwargs.setdefault("form", ClientSettingsForm(instance=self.tenant))
        rule = PracticeRule.objects.filter(tenant=self.tenant, student=None).first()
        return super().get_context_data(
            rule=rule or PracticeRule(),
            own_rule=rule,
            skills=[(s, LABELS[s]) for s in SKILLS],
            **kwargs,
        )

    def post(self, request):
        form = ClientSettingsForm(request.POST, request.FILES, instance=self.tenant)
        if form.is_valid():
            form.save()
            messages.success(request, "Settings saved.")
            return redirect("clients:settings")
        self.tenant.refresh_from_db()
        return self.render_to_response(self.get_context_data(form=form), status=400)
