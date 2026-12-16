from django.db import models


class Member(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=30, blank=True)
    plan_duration = models.CharField(max_length=40, blank=True)
    remaining_days = models.PositiveIntegerField(default=0)
    remaining_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    plans_taken = models.PositiveIntegerField(default=1)
    joined_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    @property
    def membership_status(self):
        if not self.is_active or self.remaining_days == 0:
            return "Expired"
        if self.remaining_days <= 7:
            return "Expiring soon"
        return "Active"
