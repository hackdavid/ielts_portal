from django.contrib import admin
from django.db.models import Count
from django.urls import path, reverse
from django.utils.html import format_html

from . import timing
from .models import (
    Asset,
    Exam,
    MockPack,
    MockPackItem,
    MockPackSection,
    PortalSettings,
    Question,
    QuestionType,
    SectionTiming,
    Stimulus,
    StudyAid,
    Tag,
)


class SectionTimingInline(admin.TabularInline):
    model = SectionTiming
    extra = 0
    verbose_name_plural = "Section timings (real-exam defaults)"


class MockPackSectionInline(admin.TabularInline):
    model = MockPackSection
    extra = 0
    verbose_name_plural = "Section order / timing overrides (empty = exam default)"


@admin.register(SectionTiming)
class SectionTimingAdmin(admin.ModelAdmin):
    list_display = ["exam", "section", "order", "duration_sec", "extra_sec"]
    list_filter = ["exam"]


@admin.register(MockPackSection)
class MockPackSectionAdmin(admin.ModelAdmin):
    list_display = ["pack", "section", "order", "duration_sec"]
    list_filter = ["pack__exam"]


class QuestionTypeInline(admin.TabularInline):
    model = QuestionType
    extra = 0
    fields = ["code", "name", "section", "engine", "default_time_sec"]
    show_change_link = True


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "kind", "is_active"]
    list_filter = ["kind", "is_active"]
    search_fields = ["name", "code"]
    prepopulated_fields = {"slug": ["name"]}
    inlines = [SectionTimingInline, QuestionTypeInline]

    def get_urls(self):
        view = self.admin_site.admin_view(
            lambda request, pk: timing.exam_timing(self, request, pk)
        )
        return [
            path("<int:pk>/timing/", view, name="catalog_exam_timing"),
            *super().get_urls(),
        ]


@admin.register(QuestionType)
class QuestionTypeAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "exam", "section", "engine", "default_time_sec"]
    list_filter = ["exam", "section", "engine"]
    search_fields = ["code", "name"]
    list_editable = ["default_time_sec"]
    list_select_related = ["exam"]


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["label", "slug", "kind"]
    list_filter = ["kind"]
    search_fields = ["label", "slug"]
    prepopulated_fields = {"slug": ["label"]}


def media_preview(asset):
    if not asset or not asset.pk or not asset.file:
        return "—"
    if asset.kind == Asset.Kind.AUDIO:
        return format_html(
            '<audio controls preload="none" style="height:32px" src="{}"></audio>',
            asset.file.url,
        )
    if asset.kind == Asset.Kind.IMAGE:
        return format_html(
            '<img src="{}" alt="" loading="lazy" style="max-height:140px">',
            asset.file.url,
        )
    return "—"


@admin.register(PortalSettings)
class PortalSettingsAdmin(admin.ModelAdmin):
    fields = ["smart_minutes", "target_success", "speech_to_text", "read_aloud"]

    def has_add_permission(self, request):
        return not PortalSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        from django.shortcuts import redirect

        if not self.has_view_or_change_permission(request):
            return super().changelist_view(request, extra_context)
        if not PortalSettings.objects.exists():
            PortalSettings().save()
        return redirect("admin:catalog_portalsettings_change", 1)


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "preview",
        "kind",
        "role",
        "provider",
        "file",
        "content_type",
        "duration_ms",
        "tenant",
        "created_at",
    ]
    list_filter = ["kind", "tenant"]
    search_fields = ["file", "content_type"]
    readonly_fields = ["preview"]

    def get_queryset(self, request):
        # Student recordings are private; teachers hear them in the review page.
        return super().get_queryset(request).exclude(role=Asset.Role.RECORDING)

    @admin.display(description="Preview")
    def preview(self, obj):
        return media_preview(obj)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = [
        "title",
        "exam",
        "question_type",
        "difficulty",
        "pool",
        "origin",
        "is_prediction",
        "is_active",
        "version",
        "tenant",
    ]
    list_filter = [
        "exam",
        "question_type__section",
        "pool",
        "origin",
        "is_prediction",
        "is_active",
        "difficulty",
    ]
    search_fields = ["title"]
    autocomplete_fields = [
        "question_type",
        "tenant",
        "tags",
        "assets",
        "audio",
        "stimulus",
        "topic",
    ]
    readonly_fields = ["stored_media", "id", "content_hash", "created_at", "updated_at"]
    list_select_related = ["exam", "question_type", "tenant"]
    actions = ["activate", "deactivate"]

    @admin.display(description="Recording / image")
    def stored_media(self, obj):
        image = Asset.objects.filter(pk=(obj.stem or {}).get("_image_asset")).first()
        audio = media_preview(obj.audio)
        return format_html("{} {}", audio, media_preview(image)) if image else audio

    @admin.action(description="Show selected questions to students")
    def activate(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_active=True)} shown.")

    @admin.action(description="Hide selected questions from students")
    def deactivate(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_active=False)} hidden.")


class MockPackItemInline(admin.TabularInline):
    model = MockPackItem
    extra = 0
    autocomplete_fields = ["question"]


@admin.register(MockPack)
class MockPackAdmin(admin.ModelAdmin):
    list_display = [
        "title",
        "exam",
        "question_sets",
        "timing_link",
        "is_free",
        "is_active",
        "tenant",
    ]
    list_editable = ["is_free", "is_active"]
    list_select_related = ["exam", "tenant"]
    list_filter = ["exam", "mode_default", "is_free", "is_active"]
    search_fields = ["title", "slug"]
    prepopulated_fields = {"slug": ["title"]}
    inlines = [MockPackSectionInline, MockPackItemInline]

    def get_urls(self):
        view = self.admin_site.admin_view(
            lambda request, pk: timing.mock_timing(self, request, pk)
        )
        return [
            path("<int:pk>/timing/", view, name="catalog_mockpack_timing"),
            *super().get_urls(),
        ]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_sets=Count("items"))

    @admin.display(description="Question sets", ordering="_sets")
    def question_sets(self, obj):
        return obj._sets

    @admin.display(description="Time")
    def timing_link(self, obj):
        plan = obj.section_plan()
        custom = " (custom)" if any(r["is_override"] for r in plan) else ""
        return format_html(
            '<a href="{}">{} min{}</a>',
            reverse("admin:catalog_mockpack_timing", args=[obj.pk]),
            round(sum(r["duration_sec"] + r["extra_sec"] for r in plan) / 60),
            custom,
        )


@admin.register(StudyAid)
class StudyAidAdmin(admin.ModelAdmin):
    list_display = ["title", "exam", "is_active", "updated_at"]
    list_filter = ["exam", "is_active"]
    search_fields = ["title", "slug"]
    prepopulated_fields = {"slug": ["title"]}
    autocomplete_fields = ["tags"]


@admin.register(MockPackItem)
class MockPackItemAdmin(admin.ModelAdmin):
    list_display = ["pack", "order", "question", "section_code", "time_override_sec"]
    list_filter = ["pack__exam", "section_code"]
    search_fields = ["pack__title", "question__title"]
    autocomplete_fields = ["pack", "question"]


@admin.register(Stimulus)
class StimulusAdmin(admin.ModelAdmin):
    list_display = ["title", "exam", "kind", "audio", "image", "created_at"]
    list_filter = ["exam", "kind"]
    search_fields = ["title", "body"]
    autocomplete_fields = ["audio", "image", "topic"]
    readonly_fields = ["id", "content_hash", "created_at", "updated_at"]
