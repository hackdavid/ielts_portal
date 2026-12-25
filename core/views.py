import mimetypes

from django.core.exceptions import SuspiciousFileOperation
from django.core.files.storage import default_storage
from django.http import Http404, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from .files import ranged_response


@require_GET
def health(request):
    return JsonResponse({"ok": True, "status": "ok", "time": timezone.now()})


PRIVATE_MEDIA_DIRS = ("recordings",)


def local_media(request, path):
    """Study media kept on local disk, for signed-in users only.

    Student recordings are never served here; `attempts:recording` checks the
    owner. (With R2 storage, media uses signed links and skips this view.)
    """
    if any(part in PRIVATE_MEDIA_DIRS for part in path.split("/")):
        raise Http404
    if not request.user.is_authenticated:
        raise Http404
    try:
        if not default_storage.exists(path):
            raise Http404
    except SuspiciousFileOperation:
        raise Http404 from None
    content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
    response = ranged_response(request, default_storage.open(path), content_type)
    if content_type.startswith(("text/", "image/svg")):
        response["Content-Disposition"] = "attachment"
    response["X-Content-Type-Options"] = "nosniff"
    return response
