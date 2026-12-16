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

PLAN_FEES = {
    "3 months": 4900,
    "6 months": 8000,
    "1 year": 14000,
}

PAYMENT_METHOD_CHOICES = (
    ("card", "Card"),
    ("cash", "Cash"),
    ("other", "Other"),
)
