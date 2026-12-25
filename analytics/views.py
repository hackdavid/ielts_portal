from django.contrib import messages
from django.db.models import Prefetch
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.views.generic import ListView, TemplateView, View

from accounts.permissions import StudentRequiredMixin
from accounts.services import get_profile
from attempts.models import Attempt
from attempts.services import open_adaptive, start_adaptive
from catalog.access import visible
from catalog.models import Exam, PortalSettings, Question, Section
from catalog.views import exam_packs, labelled_plan, practice_sections
from scoring.models import ScoreBreakdown

from . import adaptive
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
            context.update(
                packs=packs,
                sections=practice_sections(exam, self.request),
                skills=skills,
                next_step=next_step(skills, exam, in_progress, packs),
                smart={
                    "minutes": MINUTES,
                    "default": PortalSettings.load().smart_minutes,
                    "focus": adaptive.focus_types(user, exam, target),
                    "overview": adaptive.overview(user, exam, target),
                    "open": open_adaptive(user, exam),
                },
            )
        return context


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
        chosen = adaptive.build_session(
            request.user,
            exam,
            visible(Question.objects.all(), request),
            minutes=minutes,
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
