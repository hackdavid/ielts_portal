import re

from django.conf import settings
from django.core.files.storage import default_storage


def site(request):
    return {
        "PRACTICE_SCORE_DISCLAIMER": settings.PRACTICE_SCORE_DISCLAIMER,
        "CONTACT_EMAIL": settings.CONTACT_EMAIL,
        "auth_context": getattr(request, "auth_context", None),
    }


# (label, icon, view names, shown in the phone tab bar)
STUDENT_NAV = [
    ("Dashboard", "home", {"analytics:dashboard"}, True),
    (
        "Practice",
        "grid",
        {"catalog:exam_list", "catalog:exam_detail", "catalog:qtype_list"},
        True,
    ),
    (
        "Mock tests",
        "layers",
        {"catalog:mock_list", "catalog:mock_detail", "plans:locked"},
        True,
    ),
    ("My path", "route", {"analytics:path"}, True),
    ("Insights", "trend", {"analytics:insights"}, True),
    (
        "Results",
        "chart",
        {"analytics:results", "attempts:done", "attempts:review"},
        False,
    ),
]
CLIENT_NAV = [
    ("Overview", "home", {"clients:console"}, True),
    ("Students", "users", {"clients:students", "clients:student_detail"}, True),
    (
        "Mock tests",
        "layers",
        {"clients:mocks", "clients:mock", "clients:mock_new", "clients:question"},
        True,
    ),
    ("Results", "chart", {"clients:results", "clients:attempt"}, True),
    ("Invites", "mail", {"clients:access"}, False),
    ("Settings", "settings", {"clients:settings"}, True),
]
ADMIN_NAV = [
    ("Clients", "building", {"manage:overview", "manage:client"}, True),
    ("Add a client", "spark", {"manage:onboard"}, True),
    ("Site admin", "settings", set(), True),
]


def _student_urls(user):
    from django.urls import reverse

    from accounts.services import get_profile
    from catalog.models import Exam

    exam = get_profile(user).primary_exam
    if exam is None or not exam.is_active:
        exam = Exam.objects.filter(code="IELTS_ACADEMIC", is_active=True).first()
    exams = reverse("catalog:exam_list")
    return [
        reverse("analytics:dashboard"),
        reverse("catalog:exam_detail", args=[exam.slug]) + "?tab=types"
        if exam
        else exams,
        reverse("catalog:mock_list", args=[exam.slug]) if exam else exams,
        reverse("analytics:path"),
        reverse("analytics:insights"),
        reverse("analytics:results"),
    ]


def app_nav(request):
    """Sidebar / bottom-tab items for the student and org app shells."""
    from django.urls import reverse

    from accounts.models import Role

    context = getattr(request, "auth_context", None)
    if not context or not request.user.is_authenticated:
        return {}
    match = request.resolver_match
    view = match.view_name if match else ""
    if context["role"] == Role.STUDENT:
        rows, urls = STUDENT_NAV, _student_urls(request.user)
    elif context["role"] == Role.ORG or (
        context["acting"] and not view.startswith("manage:")
    ):
        names = ("console", "students", "mocks", "results", "access", "settings")
        rows, urls = CLIENT_NAV, [reverse(f"clients:{n}") for n in names]
    else:
        names = ("manage:overview", "manage:onboard", "admin:index")
        rows, urls = ADMIN_NAV, [reverse(n) for n in names]
    return {
        "app_nav": [
            {
                "label": label,
                "icon": icon,
                "url": url,
                "active": view in names,
                "phone": phone,
            }
            for (label, icon, names, phone), url in zip(rows, urls)
        ],
        "client_side": rows is CLIENT_NAV,
        "brand": _brand(context),
    }


def contrast_on_white(color):
    """WCAG contrast ratio of a #rrggbb colour against white."""
    parts = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (
        p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts
    )
    return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05)


def _brand(context):
    """The client's colour and logo, for its students and staff."""
    color = context["color"]
    ok = re.fullmatch(r"#[0-9a-fA-F]{6}", color or "") and contrast_on_white(color) >= 3
    logo = default_storage.url(context["logo"]) if context["logo"] else ""
    return {"color": color if ok else "", "logo": logo}
