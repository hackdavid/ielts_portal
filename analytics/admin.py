from django.contrib import admin

from .models import DailyTask, LearnerProgress, SkillSnapshot, SkillState, XpEvent


@admin.register(SkillState)
class SkillStateAdmin(admin.ModelAdmin):
    list_display = [
        "user", "exam", "question_type", "mastery", "answers", "streak", "due_at",
    ]  # fmt: skip
    list_filter = ["exam", "question_type__section"]
    search_fields = ["user__username", "user__email", "question_type__code"]
    list_select_related = ["user", "exam", "question_type"]
    actions = ["rebuild"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.action(description="Rebuild from scored answers", permissions=["view"])
    def rebuild(self, request, queryset):
        from .adaptive import rebuild_skills

        pairs = {(s.user, s.exam) for s in queryset.select_related("user", "exam")}
        for user, exam in pairs:
            rebuild_skills(user, exam)
        self.message_user(request, f"Rebuilt {len(pairs)} student profile(s).")


class ReadOnlyAdmin(admin.ModelAdmin):
    """Rows written by the level system; look, don't touch."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(LearnerProgress)
class LearnerProgressAdmin(ReadOnlyAdmin):
    list_display = ["user", "exam", "stage", "reached_at"]
    list_filter = ["exam", "stage"]
    search_fields = ["user__username", "user__email"]


@admin.register(XpEvent)
class XpEventAdmin(ReadOnlyAdmin):
    list_display = ["user", "exam", "label", "amount", "earned_on"]
    list_filter = ["exam", "earned_on"]
    search_fields = ["user__username", "user__email"]


@admin.register(DailyTask)
class DailyTaskAdmin(ReadOnlyAdmin):
    list_display = ["user", "day", "title", "done", "target"]
    list_filter = ["exam", "kind", "day"]
    search_fields = ["user__username", "user__email"]


@admin.register(SkillSnapshot)
class SkillSnapshotAdmin(ReadOnlyAdmin):
    list_display = ["user", "exam", "day", "sections"]
    list_filter = ["exam"]
    search_fields = ["user__username", "user__email"]
