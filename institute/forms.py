import re

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email


class InviteForm(forms.Form):
    emails = forms.CharField(
        label="Student emails",
        max_length=20_000,
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "class": "field",
                "placeholder": "one@example.com, two@example.com",
            }
        ),
    )

    def clean_emails(self):
        found = []
        for raw in re.split(r"[\s,;]+", self.cleaned_data["emails"].strip()):
            email = raw.strip().lower()
            if not email:
                continue
            try:
                validate_email(email)
            except ValidationError:
                raise ValidationError(f"“{raw}” is not an email address.") from None
            if email not in found:
                found.append(email)
        if len(found) > 500:
            raise ValidationError("Invite at most 500 students at a time.")
        return found
