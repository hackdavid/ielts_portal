from collections import Counter

from django.core.exceptions import ValidationError
from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView, View

from accounts.permissions import RoleRequiredMixin

from .access import mark_locked, visible
from .demo import SECTION_ORDER
from .models import Exam, MockPack, MockPackItem, Question, Section, Tag

SECTION_LABELS = dict(Section.choices)


def _chip(request, key, value, label):
    params = request.GET.copy()
    active = params.get(key) == value
    if active:
        params.pop(key)
    else:
        params[key] = value
    query = params.urlencode()
    return {"label": label, "url": f"?{query}" if query else "?", "active": active}


def practice_sections(exam, request):
    """Question categories grouped by section (exam order) with visible counts."""
    questions = visible(
        Question.objects.filter(exam=exam, pool__in=Question.PRACTICE_POOLS), request
    )
    counts = dict(
        questions.values("question_type")
        .annotate(n=Count("id"))
        .values_list("question_type", "n")
    )
    sections = []
    for section in SECTION_ORDER.get(exam.kind, [c for c, _ in Section.choices]):
        qtypes = list(exam.question_types.filter(section=section).order_by("pk"))
        for qt in qtypes:
            qt.question_count = counts.get(qt.pk, 0)
        qtypes = [qt for qt in qtypes if qt.question_count]
        if qtypes:
            sections.append(
                {"code": section, "label": SECTION_LABELS[section], "qtypes": qtypes}
            )
    return sections


def labelled_plan(pack):
    counts = Counter(i.section_code for i in pack.items.all())
    plan = pack.section_plan()
    for row in plan:
        row["label"] = SECTION_LABELS.get(row["section"], row["section"])
        row["sets"] = counts.get(row["section"], 0)
    return plan


def with_plans(packs):
    """Load everything `section_plan` needs up front (no query per mock)."""
    return packs.select_related("exam").prefetch_related(
        "sections",
        "exam__section_timings",
        Prefetch("items", MockPackItem.objects.only("pack_id", "section_code")),
    )


def exam_packs(exam, request):
    packs = visible(exam.mock_packs.annotate(item_count=Count("items")), request)
    return with_totals(
        mark_locked(request, with_plans(packs).order_by("-is_free", "title"))
    )


def with_totals(packs):
    for pack in packs:
        pack.total_sec = pack.total_seconds
    return packs


class ExamMixin(RoleRequiredMixin):
    def get_exam(self):
        return get_object_or_404(Exam, slug=self.kwargs["slug"], is_active=True)


class ExamListView(RoleRequiredMixin, TemplateView):
    template_name = "catalog/exam_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        exams = list(
            Exam.objects.filter(is_active=True).annotate(
                type_count=Count(
                    "question_types",
                    filter=Q(question_types__questions__is_active=True),
                    distinct=True,
                )
            )
        )
        for exam in exams:
            exam.mock_count = visible(exam.mock_packs.all(), self.request).count()
        context["exams"] = exams
        return context


class ExamDetailView(ExamMixin, TemplateView):
    template_name = "catalog/exam_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        exam = self.get_exam()
        context.update(
            exam=exam,
            sections=practice_sections(exam, self.request),
            packs=exam_packs(exam, self.request),
            tab=self.request.GET.get("tab")
            if self.request.GET.get("tab") in ("mocks", "types", "sections")
            else "mocks",
        )
        return context


class QuestionTypeListView(ExamMixin, TemplateView):
    template_name = "catalog/qtype_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        exam = self.get_exam()
        qtype = get_object_or_404(exam.question_types, code=self.kwargs["code"])
        params = self.request.GET
        questions = visible(
            Question.objects.filter(
                question_type=qtype, pool__in=Question.PRACTICE_POOLS
            ),
            self.request,
        )
        if params.get("prediction") == "1":
            questions = questions.filter(is_prediction=True)
        if params.get("difficulty") in {str(i) for i in range(1, 6)}:
            questions = questions.filter(difficulty=int(params["difficulty"]))
        topics = Tag.objects.filter(
            kind=Tag.Kind.TOPIC, questions__question_type=qtype
        ).distinct()
        if params.get("topic"):
            questions = questions.filter(tags__slug=params["topic"])
        context.update(
            exam=exam,
            qtype=qtype,
            questions=questions.only("id", "title", "difficulty", "is_prediction")
            .prefetch_related("tags")
            .order_by("title")
            .distinct(),
            prediction_chip=_chip(self.request, "prediction", "1", "Prediction"),
            difficulty_chips=[
                _chip(self.request, "difficulty", str(i), f"Level {i}")
                for i in range(1, 6)
            ],
            topic_chips=[_chip(self.request, "topic", t.slug, t.label) for t in topics],
            filtered=any(params.get(k) for k in ("prediction", "difficulty", "topic")),
        )
        return context


class MockListView(ExamMixin, TemplateView):
    template_name = "catalog/mock_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        exam = self.get_exam()
        packs = visible(
            exam.mock_packs.annotate(item_count=Count("items")), self.request
        )
        if self.request.GET.get("free") == "1":
            packs = packs.filter(is_free=True)
        context.update(
            exam=exam,
            packs=with_totals(
                mark_locked(
                    self.request, with_plans(packs).order_by("-is_free", "title")
                )
            ),
            free_chip=_chip(self.request, "free", "1", "Free only"),
        )
        return context


def _get_pack(request, pk):
    pack = get_object_or_404(
        visible(MockPack.objects.select_related("exam"), request), pk=pk
    )
    return mark_locked(request, [pack])[0]


class MockDetailView(RoleRequiredMixin, TemplateView):
    template_name = "catalog/mock_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pack = _get_pack(self.request, self.kwargs["pk"])
        plan = labelled_plan(pack)
        context.update(
            pack=pack,
            exam=pack.exam,
            sections=plan,
            item_count=sum(r["sets"] for r in plan),
            total_sec=sum(r["duration_sec"] + r["extra_sec"] for r in plan),
        )
        return context


@method_decorator(require_POST, name="dispatch")
class StartMockView(RoleRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        from attempts.services import start_pack

        pack = _get_pack(request, kwargs["pk"])
        if pack.locked:
            return redirect("plans:locked")
        section = request.POST.get("section") or None
        if section and section not in Section.values:
            section = None
        attempt = start_pack(request, pack, section)
        if attempt is None:
            return redirect("catalog:mock_detail", pack.pk)
        return redirect("attempts:play", attempt.pk)


@method_decorator(require_POST, name="dispatch")
class PracticeStartView(ExamMixin, View):
    def post(self, request, *args, **kwargs):
        from attempts.services import questions_for, start_questions

        exam = self.get_exam()
        qtype = get_object_or_404(exam.question_types, code=self.kwargs["code"])
        question_id = request.POST.get("question") or None
        try:
            questions = questions_for(
                qtype,
                visible(Question.objects.all(), request),
                question_id,
                user=request.user,
            )
            attempt = start_questions(request, qtype, questions)
        except ValidationError:
            attempt = None
        if attempt is None:
            return redirect("catalog:qtype_list", exam.slug, qtype.code)
        return redirect("attempts:play", attempt.pk)
