from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django import forms
from django.utils import timezone

from .models import Member
from .plans import PAYMENT_METHOD_CHOICES, PLAN_CHOICES, PLAN_DAYS, PLAN_FEES


class MemberAdminForm(forms.ModelForm):
    plan_duration = forms.ChoiceField(
        choices=PLAN_CHOICES,
        label="Membership plan",
        widget=forms.RadioSelect,
    )
    remaining_amount = forms.DecimalField(
        decimal_places=2,
        max_digits=10,
        required=False,
        disabled=True,
        label="Remaining amount",
    )

    class Meta:
        model = Member
        fields = (
            "name",
            "phone",
            "email",
            "plan_duration",
            "total_fee",
            "paid_amount",
            "payment_method",
        )
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Aarav Sharma"}),
            "phone": forms.TextInput(attrs={"placeholder": "e.g. +91 90000 01001"}),
            "email": forms.EmailInput(
                attrs={"placeholder": "e.g. aarav@example.com"}
            ),
            "paid_amount": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "payment_method": forms.RadioSelect,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_plan_duration = self.instance.plan_duration
        self.fields["total_fee"].disabled = True
        self.fields["total_fee"].label = "Total fee"
        self.fields["total_fee"].widget.attrs.update({"min": 0, "step": "0.01"})
        self.fields["paid_amount"].label = "Paid amount"
        self.fields["payment_method"].choices = (
            ("", "Select a payment method"),
            *PAYMENT_METHOD_CHOICES,
        )

        if not self.instance.pk and not self.is_bound:
            self.initial["plan_duration"] = (
                self.initial.get("plan_duration") or "3 months"
            )
        elif self.instance.pk and self.instance.plan_duration not in dict(PLAN_CHOICES):
            value = self.instance.plan_duration
            self.fields["plan_duration"].choices += ((value, value),)

        selected_plan = (
            self.data.get(self.add_prefix("plan_duration"))
            if self.is_bound
            else self.initial.get("plan_duration", self.instance.plan_duration)
        )
        total_fee = self._fee_for_plan(selected_plan)
        if total_fee is None:
            total_fee = self.instance.total_fee
        self.initial["total_fee"] = total_fee

        paid_value = (
            self.data.get(self.add_prefix("paid_amount"))
            if self.is_bound
            else self.initial.get("paid_amount", self.instance.paid_amount)
        )
        try:
            paid_amount = Decimal(paid_value or "0")
            if not paid_amount.is_finite():
                raise InvalidOperation
        except (InvalidOperation, TypeError):
            paid_amount = self.instance.paid_amount
        self.fields["remaining_amount"].initial = max(
            total_fee - paid_amount,
            Decimal("0"),
        )

    def clean(self):
        cleaned_data = super().clean()
        plan_duration = cleaned_data.get("plan_duration")
        total_fee = self._fee_for_plan(plan_duration)
        if total_fee is None:
            total_fee = self.instance.total_fee
        cleaned_data["total_fee"] = total_fee
        paid_amount = cleaned_data.get("paid_amount")
        if paid_amount is not None:
            cleaned_data["remaining_amount"] = max(
                total_fee - paid_amount,
                Decimal("0"),
            )
        payment_method = cleaned_data.get("payment_method")
        if paid_amount is not None and paid_amount > total_fee:
            self.add_error(
                "paid_amount",
                "Paid amount cannot exceed the total fee for this plan.",
            )
        if (
            paid_amount is not None
            and paid_amount > 0
            and not payment_method
            and (
                not self.instance.pk
                or paid_amount != self.instance.paid_amount
            )
        ):
            self.add_error(
                "payment_method",
                "Choose a payment method for this payment.",
            )
        return cleaned_data

    def save(self, commit=True):
        member = super().save(commit=False)
        member.total_fee = self.cleaned_data["total_fee"]
        if (
            not member.pk
            or member.plan_duration != self.original_plan_duration
        ):
            plan_days = PLAN_DAYS.get(member.plan_duration)
            if plan_days is not None:
                member.membership_ends_at = (
                    timezone.localdate() + timedelta(days=plan_days)
                )
        if commit:
            member.save()
            self.save_m2m()
        return member

    @staticmethod
    def _fee_for_plan(plan_duration):
        fee = PLAN_FEES.get(plan_duration)
        return Decimal(fee) if fee is not None else None
