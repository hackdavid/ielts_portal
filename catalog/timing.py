"""Admin screens for section times: the exam standard and each mock test."""

from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse

from .models import Exam, MockPack, MockPackSection, Section, SectionTiming

LABELS = dict(Section.choices)
MAX_MINUTES = 300


def minutes_field(**kwargs):
    return forms.DecimalField(
        min_value=0, max_value=MAX_MINUTES, decimal_places=2, **kwargs
    )


class TimingRow(forms.Form):
    minutes = minutes_field(required=False)
    review = minutes_field(required=False)

    def clean_minutes(self):
        value = self.cleaned_data["minutes"]
        if value is not None and value <= 0:
            raise forms.ValidationError("Use more than 0 minutes.")
        return value


def _seconds(minutes):
    return None if minutes is None else int(round(minutes * 60))


def _minutes(seconds):
    if seconds is None:
        return None
    return int(seconds / 60) if seconds % 60 == 0 else round(seconds / 60, 2)


def _render(admin_site, request, **context):
    return TemplateResponse(
        request,
        "admin/catalog/timing.html",
        {**admin_site.each_context(request), **context},
    )


def mock_timing(admin, request, pk):
    """Times for one mock. An empty box means "use the exam standard"."""
    pack = get_object_or_404(MockPack.objects.select_related("exam"), pk=pk)
    if not admin.has_change_permission(request, pack):
        raise PermissionDenied
    own = {s.section: s for s in pack.sections.all()}
    rows = []
    for row in pack.section_plan():
        saved = own.get(row["section"])
        form = TimingRow(
            request.POST or None,
            prefix=row["section"],
            initial={
                "minutes": _minutes(saved.duration_sec) if saved else None,
                "review": _minutes(saved.extra_sec) if saved else None,
            },
        )
        rows.append(
            {
                "label": LABELS[row["section"]],
                "section": row["section"],
                "form": form,
                "standard": _minutes(row["standard_sec"]),
                "standard_review": _minutes(row["standard_extra_sec"]),
            }
        )
    if request.method == "POST":
        if "reset" in request.POST:
            pack.sections.update(duration_sec=None, extra_sec=None)
            admin.log_change(request, pack, "Reset timings to the exam standard.")
            messages.success(request, "This mock now uses the standard exam times.")
            return redirect(request.path)
        if all([r["form"].is_valid() for r in rows]):
            with transaction.atomic():
                for order, row in enumerate(rows, start=1):
                    data = row["form"].cleaned_data
                    MockPackSection.objects.update_or_create(
                        pack=pack,
                        section=row["section"],
                        defaults={
                            "duration_sec": _seconds(data["minutes"]),
                            "extra_sec": _seconds(data["review"]),
                        },
                        create_defaults={
                            "order": order,
                            "duration_sec": _seconds(data["minutes"]),
                            "extra_sec": _seconds(data["review"]),
                        },
                    )
            admin.log_change(request, pack, "Changed section timings.")
            messages.success(
                request,
                "Times saved. They apply to attempts that start from now on.",
            )
            return redirect(request.path)
    return _render(
        admin.admin_site,
        request,
        title=f"Timing: {pack.title}",
        rows=rows,
        total=_minutes(pack.total_seconds),
        back="admin:catalog_mockpack_change",
        pk=pack.pk,
        opts=MockPack._meta,
        is_mock=True,
        exam=pack.exam,
        presets=[("Standard", 1), ("Extra time (+25%)", 1.25), ("Half length", 0.5)],
    )


def exam_timing(admin, request, pk):
    """The standard times that every mock of an exam uses by default."""
    exam = get_object_or_404(Exam, pk=pk)
    if not admin.has_change_permission(request, exam):
        raise PermissionDenied
    timings = list(exam.section_timings.all())
    rows = [
        {
            "label": LABELS[t.section],
            "section": t.section,
            "timing": t,
            "note": t.notes,
            "form": TimingRow(
                request.POST or None,
                prefix=t.section,
                initial={
                    "minutes": _minutes(t.duration_sec),
                    "review": _minutes(t.extra_sec),
                },
            ),
        }
        for t in timings
    ]
    if request.method == "POST":
        valid = all([r["form"].is_valid() for r in rows])
        for row in rows:
            if valid and row["form"].cleaned_data["minutes"] is None:
                row["form"].add_error("minutes", "Enter the time in minutes.")
                valid = False
        if valid:
            with transaction.atomic():
                for row in rows:
                    data = row["form"].cleaned_data
                    SectionTiming.objects.filter(pk=row["timing"].pk).update(
                        duration_sec=_seconds(data["minutes"]),
                        extra_sec=_seconds(data["review"]) or 0,
                    )
            admin.log_change(request, exam, "Changed standard section timings.")
            messages.success(request, "Standard times saved.")
            return redirect(request.path)
    return _render(
        admin.admin_site,
        request,
        title=f"Standard timing: {exam.name}",
        rows=rows,
        total=_minutes(sum(t.duration_sec + t.extra_sec for t in timings)),
        back="admin:catalog_exam_change",
        pk=exam.pk,
        opts=Exam._meta,
        is_mock=False,
        exam=exam,
    )
