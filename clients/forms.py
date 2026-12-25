import re

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from catalog.models import Exam, MockPack, Section
from core.context_processors import contrast_on_white
from tenancy.models import Tenant

from .builder import LEVELS, sections_of
from .models import MockAssignment, PracticeRule


def parse_emails(text, limit=500):
    found = []
    for raw in re.split(r"[\s,;]+", (text or "").strip()):
        email = raw.strip().lower()
        if not email:
            continue
        try:
            validate_email(email)
        except ValidationError:
            raise ValidationError(f"“{raw}” is not an email address.") from None
        if email not in found:
            found.append(email)
    if len(found) > limit:
        raise ValidationError(f"Add at most {limit} addresses at a time.")
    return found


class EmailsField(forms.CharField):
    def __init__(self, **kwargs):
        kwargs.setdefault("max_length", 20_000)
        kwargs.setdefault(
            "widget",
            forms.Textarea(
                attrs={
                    "rows": 3,
                    "class": "field",
                    "placeholder": "one@example.com, two@example.com",
                }
            ),
        )
        super().__init__(**kwargs)

    def clean(self, value):
        return parse_emails(super().clean(value))


class InviteForm(forms.Form):
    emails = EmailsField(label="Student emails")


class MockBuilderForm(forms.Form):
    """Exam, title and, for each skill, how many questions, how long, how hard."""

    title = forms.CharField(max_length=120)
    exam = forms.ModelChoiceField(Exam.objects.filter(is_active=True))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for code in ("listening", "reading", "writing", "speaking"):
            self.fields[f"{code}_questions"] = forms.IntegerField(
                min_value=0, max_value=80, required=False
            )
            self.fields[f"{code}_minutes"] = forms.IntegerField(
                min_value=1, max_value=180, required=False
            )
            self.fields[f"{code}_level"] = forms.ChoiceField(
                choices=[(k, v[0]) for k, v in LEVELS.items()], required=False
            )

    def clean(self):
        data = super().clean()
        exam = data.get("exam")
        if not exam:
            return data
        plan = []
        for section in sections_of(exam):
            count = data.get(f"{section}_questions") or 0
            if not count:
                continue
            minutes = data.get(f"{section}_minutes")
            if not minutes:
                self.add_error(
                    f"{section}_minutes",
                    f"Set the minutes for {Section(section).label}.",
                )
                continue
            plan.append(
                {
                    "section": section,
                    "questions": count,
                    "minutes": minutes,
                    "level": data.get(f"{section}_level") or "any",
                }
            )
        if not plan and not self.errors:
            raise ValidationError("Add at least one question to one skill.")
        data["plan"] = plan
        return data


class AssignForm(forms.Form):
    everyone = forms.BooleanField(required=False)
    students = forms.MultipleChoiceField(required=False)
    packs = forms.ModelMultipleChoiceField(MockPack.objects.none(), required=False)
    due_on = forms.DateField(required=False)
    note = forms.CharField(
        required=False, max_length=MockAssignment._meta.get_field("note").max_length
    )

    def __init__(self, *args, students=(), packs=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["students"].choices = [(str(pk), str(pk)) for pk in students]
        if packs is not None:
            self.fields["packs"].queryset = packs


class PracticeRuleForm(forms.Form):
    min_level = forms.IntegerField(min_value=1, max_value=5)
    max_level = forms.IntegerField(min_value=1, max_value=5)
    use_counts = forms.BooleanField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for code in ("listening", "reading", "writing", "speaking"):
            self.fields[code] = forms.IntegerField(
                min_value=0, max_value=15, required=False
            )

    def clean(self):
        data = super().clean()
        if (data.get("min_level") or 1) > (data.get("max_level") or 5):
            raise ValidationError("The lowest difficulty can't be above the highest.")
        counts = {}
        if data.get("use_counts"):
            counts = {
                c: data.get(c) or 0
                for c in ("listening", "reading", "writing", "speaking")
            }
            if not any(counts.values()):
                raise ValidationError("Give at least one skill one or more sets.")
        data["counts"] = counts
        return data

    def save(self, tenant, student=None):
        fields = ("min_level", "max_level", "counts")
        return PracticeRule.objects.update_or_create(
            tenant=tenant,
            student=student,
            defaults={f: self.cleaned_data[f] for f in fields},
        )[0]


HEX = re.compile(r"#[0-9a-fA-F]{6}$")
IMAGE_START = {b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpg", b"RIFF": "webp"}


class BrandingMixin:
    def clean_primary_color(self):
        value = self.cleaned_data["primary_color"]
        if not HEX.match(value):
            raise ValidationError("Use a colour such as #5b4cf0.")
        if contrast_on_white(value) < 3:
            raise ValidationError("That colour is too light. Pick a darker one.")
        return value.lower()

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")
        if not logo or not hasattr(logo, "content_type"):
            return logo
        if logo.size > 512 * 1024:
            raise ValidationError("Use an image under 500 KB.")
        head = logo.read(12)
        logo.seek(0)
        kind = next(
            (k for start, k in IMAGE_START.items() if head.startswith(start)), ""
        )
        if not kind:
            raise ValidationError("Use a PNG, JPG or WebP image.")
        logo.name = f"logo.{kind}"
        return logo


class ClientSettingsForm(BrandingMixin, forms.ModelForm):
    class Meta:
        model = Tenant
        fields = [
            "name", "primary_color", "logo", "mock_access",
            "contact_name", "contact_email", "contact_phone",
        ]  # fmt: skip
        labels = {"primary_color": "Brand colour"}
        widgets = {
            "primary_color": forms.TextInput(attrs={"type": "color"}),
            "mock_access": forms.RadioSelect,
        }


class ClientForm(BrandingMixin, forms.ModelForm):
    """Used by the admin to onboard or edit a client."""

    class Meta:
        model = Tenant
        fields = [
            "name", "kind", "contact_name", "contact_email", "contact_phone",
            "seat_limit", "primary_color", "logo", "mock_access",
        ]  # fmt: skip
        labels = {
            "name": "Client name",
            "kind": "Type",
            "seat_limit": "Student seats",
            "primary_color": "Brand colour",
            "mock_access": "Mocks students can see",
        }
        widgets = {"primary_color": forms.TextInput(attrs={"type": "color"})}

    premium = forms.MultipleChoiceField(
        label="Premium mocks",
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        packs = MockPack.objects.filter(tenant=None, is_active=True, is_free=False)
        self.fields["premium"].choices = [("unlimited", "All premium mocks")] + [
            (f"pack:{p.pk}", p.title) for p in packs.order_by("title")
        ]


class OnboardForm(ClientForm):
    admins = EmailsField(
        label="Client admin emails", help_text="They run the dashboard."
    )
    students = EmailsField(label="Student emails", required=False)
    make_login = forms.BooleanField(
        label="Also create a username and password for the first client admin",
        required=False,
    )

    def clean(self):
        data = super().clean()
        both = set(data.get("admins") or []) & set(data.get("students") or [])
        if both:
            self.add_error("students", f"{min(both)} is already a client admin.")
        limit = data.get("seat_limit")
        if limit and len(data.get("students") or []) > limit:
            self.add_error("students", f"That is more than the {limit} seats.")
        return data
