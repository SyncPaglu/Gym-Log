from django import forms

from .models import Member


PLAN_CHOICES = (
    ("", "Select a plan"),
    ("3 months", "3 months"),
    ("6 months", "6 months"),
    ("1 year", "1 year"),
)
PLAN_DAYS = {
    "3 months": 90,
    "6 months": 180,
    "1 year": 365,
}


class MemberAdminForm(forms.ModelForm):
    plan_duration = forms.ChoiceField(
        choices=PLAN_CHOICES,
        label="Membership plan",
        widget=forms.RadioSelect,
    )

    class Meta:
        model = Member
        fields = (
            "name",
            "phone",
            "email",
            "plan_duration",
            "remaining_days",
            "remaining_fee",
        )
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Aarav Sharma"}),
            "phone": forms.TextInput(attrs={"placeholder": "e.g. +91 90000 01001"}),
            "email": forms.EmailInput(
                attrs={"placeholder": "e.g. aarav@example.com"}
            ),
            "remaining_days": forms.NumberInput(
                attrs={"min": 0, "placeholder": "Enter days"}
            ),
            "remaining_fee": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk and not self.is_bound:
            self.initial.setdefault("plan_duration", "3 months")
        elif self.instance.pk and self.instance.plan_duration not in dict(PLAN_CHOICES):
            value = self.instance.plan_duration
            self.fields["plan_duration"].choices += ((value, value),)

    def clean(self):
        cleaned_data = super().clean()
        plan_duration = cleaned_data.get("plan_duration")
        remaining_days = cleaned_data.get("remaining_days")
        max_days = PLAN_DAYS.get(plan_duration)

        if (
            max_days is not None
            and remaining_days is not None
            and remaining_days > max_days
        ):
            self.add_error(
                "remaining_days",
                "Remaining days cannot exceed the selected plan's length.",
            )
        return cleaned_data

    def clean_remaining_fee(self):
        remaining_fee = self.cleaned_data["remaining_fee"]
        if remaining_fee < 0:
            raise forms.ValidationError("Remaining fee cannot be negative.")
        return remaining_fee
