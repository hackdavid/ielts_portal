from datetime import timedelta

from django.contrib import messages
from django.db.models import Prefetch
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.views.generic import ListView, TemplateView, View

from accounts.permissions import StudentRequiredMixin
from accounts.services import get_profile
from attempts.models import Attempt, FeedbackNote
from attempts.services import open_adaptive, start_adaptive
from catalog.access import assignments_for, practice_questions, practice_rule
from catalog.models import Exam, PortalSettings, Question, Section
from catalog.views import exam_packs, labelled_plan, practice_sections
from scoring.models import ScoreBreakdown

from . import adaptive, levels
from .insights import next_step, score_history, skill_profile, study_streak

MINUTES = (10, 20, 40)


def active_exam(request, slug=None):
    """?exam=slug, else the exam in the profile, else IELTS Academic."""
    exams = Exam.objects.filter(is_active=True)
    if slug and (chosen := exams.filter(slug=slug).first()):
        return chosen
    exam = get_profile(request.user).primary_exam
    if exam is None or not exam.is_active:
        exam = exams.filter(code="IELTS_ACADEMIC").first() or exams.first()
    return exam


def target_for(profile, exam):
    """The saved target only makes sense on the exam it was set for."""
    if profile.primary_exam_id == getattr(exam, "pk", None):
        return profile.target_score
    return None


class DashboardView(StudentRequiredMixin, TemplateView):
    template_name = "analytics/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user, profile = self.request.user, get_profile(self.request.user)
        exam = active_exam(self.request)
        attempts = user.attempts.select_related("exam", "pack").prefetch_related(
            Prefetch(
                "score_breakdown",
                queryset=ScoreBreakdown.objects.only(
                    "attempt", "overall", "scale", "items_summary"
                ),
            )
        )
        in_progress = list(
            attempts.filter(status=Attempt.Status.IN_PROGRESS).order_by("-started_at")[
                :5
            ]
        )
        context.update(
            profile=profile,
            exam=exam,
            attempt_count=attempts.count(),
            streak=study_streak(user),
            in_progress=in_progress,
            recent=attempts.exclude(status=Attempt.Status.IN_PROGRESS).order_by(
                "-submitted_at"
            )[:5],
        )
        if exam:
            packs = exam_packs(exam, self.request)
            for pack in packs:
                pack.plan = labelled_plan(pack)
            skills = skill_profile(user, exam)
            target = target_for(profile, exam)
            view = adaptive.overview(user, exam, target)
            rule = practice_rule(self.request)
            waiting = assigned_mocks(self.request, exam)
            todo = [r["pack"] for r in waiting if r["state"] != "done"]
            tasks = levels.plan_day(user, exam, todo, rule.counts if rule else None)
            for task in tasks:
                task.url = levels.task_link(task)
            context.update(
                packs=packs,
                sections=practice_sections(exam, self.request),
                skills=skills,
                next_step=next_step(skills, exam, in_progress, packs),
                smart={
                    "minutes": MINUTES,
                    "default": PortalSettings.load().smart_minutes,
                    "focus": adaptive.focus_types(user, exam, target),
                    "overview": view,
                    "open": open_adaptive(user, exam),
                    "fixed": sum(rule.counts.values()) if rule and rule.counts else 0,
                    "rule": rule,
                },
                journey=levels.journey(user, exam),
                tasks=tasks,
                tasks_done=sum(t.complete for t in tasks),
                xp_days=bars(levels.xp_by_day(user, exam)),
                suggestions=levels.suggestions(user, exam, view),
                assigned=waiting,
                graph=levels.learning_graph(user, exam, 30),
                feedback=FeedbackNote.objects.filter(
                    attempt__user=user,
                    created_at__gte=timezone.now() - timedelta(days=14),
                ).select_related("author__profile", "attempt__pack")[:3],
            )
        return context


def bars(rows):
    top = max([r["n"] for r in rows] + [1])
    return [{**r, "pct": round(100 * r["n"] / top)} for r in rows]


def assigned_mocks(request, exam):
    """This student's assignments with their state, the most urgent first."""
    from clients.services import progress_rows
    from tenancy.models import Membership

    if not assignments_for(request):
        return []
    member = Membership.objects.filter(
        user=request.user, is_active=True, tenant_id=request.auth_context["tenant_id"]
    ).select_related("user__profile", "tenant")
    if not member:
        return []
    rows = progress_rows(member[0].tenant, student=request.user, members=member)
    return [r for r in rows if r["pack"].exam_id == exam.pk and r["pack"].is_active]


class PathView(StudentRequiredMixin, TemplateView):
    """The whole road: stages, what each asks for, tasks and milestones."""

    template_name = "analytics/path.html"

    def get_context_data(self, **kwargs):
        user, profile = self.request.user, get_profile(self.request.user)
        exam = active_exam(self.request)
        view = adaptive.overview(user, exam, target_for(profile, exam))
        streak = study_streak(user)
        return super().get_context_data(
            exam=exam,
            journey=levels.journey(user, exam),
            streak=streak,
            xp_days=bars(levels.xp_by_day(user, exam, 28)),
            milestones=levels.milestones(user, exam, view, streak),
            recent_xp=user.xp_events.filter(exam=exam, amount__gt=0).order_by(
                "-earned_on", "-pk"
            )[:10],
            **kwargs,
        )


@method_decorator(require_POST, name="dispatch")
class SmartStartView(StudentRequiredMixin, View):
    """Build a personalised session and open it in the player."""

    def post(self, request):
        exam = active_exam(request, request.POST.get("exam"))
        if exam is None:
            return redirect("catalog:exam_list")
        if existing := open_adaptive(request.user, exam):
            return redirect("attempts:play", existing.pk)
        raw = request.POST.get("minutes", "")
        minutes = min(120, max(5, int(raw))) if raw.isdecimal() else None
        section = request.POST.get("section")
        section = section if section in Section.values else None
        rule = practice_rule(request)
        chosen = adaptive.build_session(
            request.user,
            exam,
            practice_questions(Question.objects.all(), request),
            minutes=minutes,
            counts=rule.counts if rule else None,
            section=section,
            target=target_for(get_profile(request.user), exam),
        )
        attempt = start_adaptive(request, exam, chosen, section or "")
        if attempt is None:
            messages.info(
                request,
                "No question fits that length. Try a longer session or another skill.",
            )
            return redirect("analytics:dashboard")
        return redirect("attempts:play", attempt.pk)


class InsightsView(StudentRequiredMixin, TemplateView):
    template_name = "analytics/insights.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user, profile = self.request.user, get_profile(self.request.user)
        exam = active_exam(self.request, self.request.GET.get("exam"))
        context.update(student_insights(user, profile, exam))
        context["exams"] = Exam.objects.filter(is_active=True)
        context["minutes"] = MINUTES
        return context


def student_insights(user, profile, exam):
    """Shared by the student's Insights page and the institute's student page."""
    target = target_for(profile, exam)
    return {
        "exam": exam,
        "profile": profile,
        "overview": adaptive.overview(user, exam, target),
        "history": score_history(user, exam),
        "graph": levels.learning_graph(user, exam),
        "streak": study_streak(user),
        "today": timezone.localdate(),
    }


class ResultsView(StudentRequiredMixin, ListView):
    template_name = "analytics/results.html"
    context_object_name = "attempts"
    paginate_by = 20

    def get_queryset(self):
        rows = self.request.user.attempts.select_related(
            "exam", "pack", "score_breakdown"
        ).order_by("-started_at")
        slug = self.request.GET.get("exam")
        self.exam = Exam.objects.filter(slug=slug).first() if slug else None
        return rows.filter(exam=self.exam) if self.exam else rows

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            exams=Exam.objects.filter(is_active=True), exam=self.exam, **kwargs
        )
