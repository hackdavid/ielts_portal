from django.contrib import admin

from .models import MockAssignment, PracticeRule


@admin.register(MockAssignment)
class MockAssignmentAdmin(admin.ModelAdmin):
    list_display = ["pack", "student", "tenant", "due_on", "created_at"]
    list_filter = ["tenant"]
    search_fields = ["pack__title", "student__email", "student__username"]
    autocomplete_fields = ["tenant", "pack", "student", "assigned_by"]
    list_select_related = ["pack", "student", "tenant"]


@admin.register(PracticeRule)
class PracticeRuleAdmin(admin.ModelAdmin):
    list_display = ["tenant", "student", "min_level", "max_level", "counts"]
    list_filter = ["tenant"]
    autocomplete_fields = ["tenant", "student"]
