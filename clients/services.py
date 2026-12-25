"""Queries and actions shared by the client dashboard and the admin area."""

import csv
from datetime import timedelta

from django.db.models import Count, Max, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from attempts.models import Attempt
from catalog.access import client_keys, is_open
from catalog.models import MockPack
from plans.models import Entitlement
from tenancy.models import Membership

from .models import MockAssignment

Status = Attempt.Status


def student_members(tenant):
    """Students of one client. Counts cover only work done with that client."""
    own = Q(user__attempts__tenant=tenant)
    week = timezone.now() - timedelta(days=7)
    return (
        Membership.objects.filter(
            tenant=tenant, is_active=True, role=Membership.Role.STUDENT
        )
        .select_related("user__profile__primary_exam")
        .annotate(
            attempt_count=Count("user__attempts", filter=own, distinct=True),
            scored_count=Count(
                "user__attempts",
                filter=own & Q(user__attempts__status=Status.SCORED),
                distinct=True,
            ),
            week_count=Count(
                "user__attempts",
                filter=own & Q(user__attempts__submitted_at__gte=week),
                distinct=True,
            ),
            last_active=Max("user__attempts__started_at", filter=own),
        )
        .order_by("user__profile__display_name", "user__email")
    )


def available_packs(tenant):
    """Mocks a client can assign: its own, free ones and premium ones it has open."""
    keys = client_keys(tenant.pk)
    packs = (
        MockPack.objects.filter(Q(tenant=None) | Q(tenant=tenant), is_active=True)
        .select_related("exam")
        .prefetch_related("sections", "exam__section_timings", "items")
        .order_by("exam__name", "title")
    )
    return [p for p in packs if is_open(p, keys, tenant.pk)]


def assign(tenant, packs, students, *, everyone, by, due_on=None, note=""):
    """Create or update assignments → how many were saved."""
    saved = 0
    for pack in packs:
        for student in [None] if everyone else students:
            MockAssignment.objects.update_or_create(
                tenant=tenant,
                pack=pack,
                student=student,
                defaults={"due_on": due_on, "note": note, "assigned_by": by},
            )
            saved += 1
    return saved


def progress_rows(tenant, *, pack=None, student=None, members=None):
    """One row per (assignment, student) with what the student has done so far."""
    rows = MockAssignment.objects.filter(tenant=tenant).select_related(
        "pack__exam", "student__profile"
    )
    if pack:
        rows = rows.filter(pack=pack)
    if student:
        rows = rows.filter(Q(student=student) | Q(student=None))
    people = {
        m.user_id: m.user
        for m in (members if members is not None else student_members(tenant))
        if student is None or m.user_id == student.pk
    }
    done = {}
    attempts = (
        Attempt.objects.filter(
            tenant=tenant, user__in=people, mode="full_mock", pack__isnull=False
        )
        .select_related("score_breakdown", "exam", "pack")
        .order_by("started_at")
    )
    for a in attempts:
        key, before = (a.pack_id, a.user_id), done.get((a.pack_id, a.user_id))
        if (
            before is None
            or before.status != Status.SCORED
            or a.status == Status.SCORED
        ):
            done[key] = a
    today, out, seen = timezone.localdate(), [], set()
    # A student's own assignment comes before one made for everyone.
    for row in sorted(rows, key=lambda r: r.student_id is None):
        for user_id in [row.student_id] if row.student_id else people:
            if user_id not in people or (row.pack_id, user_id) in seen:
                continue
            seen.add((row.pack_id, user_id))
            attempt = done.get((row.pack_id, user_id))
            if attempt is None:
                state = "overdue" if row.due_on and row.due_on < today else "todo"
            elif attempt.status == Status.IN_PROGRESS:
                state = "started"
            else:
                state = "done"
            out.append(
                {
                    "assignment": row,
                    "pack": row.pack,
                    "user": people[user_id],
                    "attempt": attempt,
                    "state": state,
                }
            )
    order = ["overdue", "started", "todo", "done"]
    out.sort(
        key=lambda r: (
            order.index(r["state"]),
            r["assignment"].due_on or today + timedelta(days=9999),
        )
    )
    return out


def attention(members, rows):
    """Students a teacher should look at first, with the reason."""
    now, out = timezone.now(), []
    overdue = {}
    for r in rows:
        if r["state"] == "overdue":
            overdue.setdefault(r["user"].pk, []).append(r["pack"].title)
    for m in members:
        if m.user_id in overdue:
            n = len(overdue[m.user_id])
            why = f"{n} overdue mock{'s' if n > 1 else ''}"
        elif m.last_active is None:
            why = "Hasn't started yet"
        elif now - m.last_active > timedelta(days=7):
            why = f"No practice for {(now - m.last_active).days} days"
        else:
            continue
        out.append({"member": m, "why": why})
    return out


def activity(attempts, days=14):
    """Finished tests per day, for the small bar chart."""
    start = timezone.localdate() - timedelta(days=days - 1)
    zone = timezone.get_current_timezone()
    counts = dict(
        attempts.filter(submitted_at__date__gte=start)
        .annotate(day=TruncDate("submitted_at", tzinfo=zone))
        .values("day")
        .annotate(n=Count("id"))
        .values_list("day", "n")
    )
    rows = [
        {
            "day": start + timedelta(days=i),
            "n": counts.get(start + timedelta(days=i), 0),
        }
        for i in range(days)
    ]
    top = max([r["n"] for r in rows] + [1])
    for r in rows:
        r["pct"] = round(100 * r["n"] / top)
    return rows


def set_premium(tenant, keys):
    """Make the client's open premium mocks exactly `keys`."""
    mine = Entitlement.objects.filter(tenant=tenant, user=None)
    mine.exclude(key__in=keys).delete()
    for key in keys:
        Entitlement.objects.get_or_create(
            tenant=tenant,
            user=None,
            key=key,
            defaults={"source": Entitlement.Source.INSTITUTE},
        )


def _cell(value):
    """Stop spreadsheet programs from running text that starts like a formula."""
    text = str(value if value is not None else "")
    return f"'{text}" if text.startswith(tuple("=+-@\t\r")) else text


def write_results(handle, attempts):
    out = csv.writer(handle)
    out.writerow(
        ["Student", "Email", "Exam", "Test", "Type", "Finished", "Overall", "Average %",
         "Listening", "Reading", "Writing", "Speaking"]
    )  # fmt: skip
    for a in attempts:
        b = getattr(a, "score_breakdown", None)
        sections = b.sections if b else {}
        marks = [
            (sections.get(s) or {}).get(
                "band", (sections.get(s) or {}).get("score", "")
            )
            for s in ("listening", "reading", "writing", "speaking")
        ]
        row = [
            a.user.profile.display_name or a.user.username,
            a.user.email,
            a.exam.name,
            a.pack.title if a.pack else "",
            a.get_mode_display(),
            timezone.localtime(a.submitted_at).strftime("%Y-%m-%d %H:%M"),
            b.overall if b and b.overall is not None else "",
            b.average_percent if b else "",
            *marks,
        ]
        out.writerow([_cell(v) for v in row])
