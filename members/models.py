from decimal import Decimal

from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from .plans import PAYMENT_METHOD_CHOICES


class Member(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True, unique=True)
    phone = models.CharField(max_length=30, blank=True)
    plan_duration = models.CharField(max_length=40, blank=True)
    membership_ends_at = models.DateField(default=timezone.localdate)
    total_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(
        max_length=10,
        choices=PAYMENT_METHOD_CHOICES,
        blank=True,
    )
    plans_taken = models.PositiveIntegerField(default=1)
    joined_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(paid_amount__gte=0) & Q(paid_amount__lte=F("total_fee")),
                name="member_paid_amount_within_total",
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def remaining_days(self):
        return max((self.membership_ends_at - timezone.localdate()).days, 0)

    @property
    def remaining_amount(self):
        return max(self.total_fee - self.paid_amount, Decimal("0"))

    @property
    def membership_status(self):
        if not self.is_active or self.remaining_days == 0:
            return "Expired"
        if self.remaining_days <= 7:
            return "Expiring soon"
        return "Active"
