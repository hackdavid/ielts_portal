from django.contrib import admin

from .models import SkillState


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
