import zoneinfo

from django.conf import settings
from django.utils import timezone
from django.utils.cache import patch_cache_control

from .services import sync_auth_context


class AuthContextMiddleware:
    """Re-check the signed-in user's role/org against the DB on every request.

    Inactive users are already dropped by ModelBackend.get_user. Pages for
    signed-in users are never cached so Back after logout can't show them.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.auth_context = None
        if request.user.is_authenticated:
            sync_auth_context(request)
        elif "auth_context" in request.session:
            del request.session["auth_context"]
        with timezone.override(self._zone(request)):
            response = self.get_response(request)
        if request.user.is_authenticated:
            patch_cache_control(
                response,
                private=True,
                no_cache=True,
                no_store=True,
                must_revalidate=True,
            )
        return response

    @staticmethod
    def _zone(request):
        """Show dates and times in the student's own time zone."""
        if not request.user.is_authenticated:
            return zoneinfo.ZoneInfo(settings.LOCAL_TIME_ZONE)
        profile = getattr(request.user, "profile", None)
        try:
            return zoneinfo.ZoneInfo(profile.timezone or settings.LOCAL_TIME_ZONE)
        except (AttributeError, ValueError, zoneinfo.ZoneInfoNotFoundError):
            return zoneinfo.ZoneInfo(settings.LOCAL_TIME_ZONE)
