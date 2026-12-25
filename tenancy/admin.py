from django.contrib import admin

from plans.models import Entitlement

from .models import AccessInvite, Membership, Tenant
from .services import seats_used


class AccessInviteInline(admin.TabularInline):
    model = AccessInvite
    extra = 1
    fields = ["email", "role", "is_active", "accepted_by", "accepted_at"]
    readonly_fields = ["accepted_by", "accepted_at"]
    verbose_name = "Access email"
    verbose_name_plural = (
        "Access emails (client admins and students allowed to sign in)"
    )


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0
    autocomplete_fields = ["user"]


class EntitlementInline(admin.TabularInline):
    model = Entitlement
    extra = 0
    fields = ["key", "expires_at", "source"]
    verbose_name = "Unlocked content"
    verbose_name_plural = 'Unlocked content ("unlimited", or "pack:<id>" for one mock)'


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "slug",
        "is_active",
        "custom_domain",
        "seats",
        "created_at",
    ]
    list_filter = ["is_active"]
    search_fields = ["name", "slug", "custom_domain"]
    prepopulated_fields = {"slug": ["name"]}
    inlines = [AccessInviteInline, EntitlementInline, MembershipInline]
    actions = ["unlock_all"]

    @admin.display(description="Seats used")
    def seats(self, obj):
        return f"{seats_used(obj)} / {obj.seat_limit or '∞'}"

    @admin.action(description="Unlock every premium mock for selected clients")
    def unlock_all(self, request, queryset):
        for tenant in queryset:
            Entitlement.objects.get_or_create(
                tenant=tenant,
                user=None,
                key="unlimited",
                defaults={"source": Entitlement.Source.INSTITUTE},
            )
        self.message_user(request, f"Unlocked for {queryset.count()} client(s).")


@admin.register(AccessInvite)
class AccessInviteAdmin(admin.ModelAdmin):
    list_display = [
        "email",
        "tenant",
        "role",
        "is_active",
        "accepted_by",
        "accepted_at",
    ]
    list_filter = ["role", "is_active", "tenant"]
    search_fields = ["email", "tenant__name"]
    autocomplete_fields = ["tenant"]
    readonly_fields = ["accepted_by", "accepted_at"]


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ["user", "tenant", "role", "is_active", "joined_at"]
    list_filter = ["role", "is_active", "tenant"]
    search_fields = ["user__username", "user__email", "tenant__name"]
    autocomplete_fields = ["tenant", "user"]
