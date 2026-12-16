from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from .models import Member


class MemberModelTests(TestCase):
    def test_member_defaults_and_string_representation(self):
        member = Member.objects.create(name="Alex Member", email="alex@example.com")

        self.assertTrue(member.is_active)
        self.assertEqual(str(member), "Alex Member")
        self.assertIsNotNone(member.joined_at)
        self.assertEqual(member.remaining_days, 0)

    def test_remaining_days_decrease_with_the_membership_end_date(self):
        today = timezone.localdate()
        member = Member.objects.create(
            name="Alex Member",
            email="alex@example.com",
            membership_ends_at=today + timedelta(days=90),
        )

        self.assertEqual(member.remaining_days, 90)
        with patch("members.models.timezone.localdate", return_value=today + timedelta(days=1)):
            self.assertEqual(member.remaining_days, 89)


class DashboardTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser(
            username="owner",
            email="owner@example.com",
            password="test-password",
        )
        self.client.force_login(self.owner)

    def test_admin_login_uses_the_owner_portal_design(self):
        self.client.logout()

        response = self.client.get(
            reverse("admin:login"),
            {"next": reverse("dashboard")},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome back")
        self.assertContains(response, "Enter your username")
        self.assertContains(response, "Enter your password")
        self.assertContains(response, "members/admin-login.css")
        self.assertContains(response, "members/admin-login.js")

    def test_admin_login_redirects_to_the_dashboard_after_authentication(self):
        self.client.logout()

        response = self.client.post(
            reverse("admin:login"),
            {
                "username": "owner",
                "password": "test-password",
                "next": reverse("dashboard"),
            },
        )

        self.assertRedirects(
            response,
            reverse("dashboard"),
            fetch_redirect_response=False,
        )

    def test_logout_form_posts_and_ends_the_session(self):
        response = self.client.get(reverse("dashboard"))

        self.assertContains(
            response,
            f'action="{reverse("admin:logout")}" method="post"',
        )
        self.assertContains(response, "Log out")

        response = self.client.post(reverse("admin:logout"))

        self.assertRedirects(
            response,
            reverse("admin:login"),
            fetch_redirect_response=False,
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_add_member_page_uses_the_registration_design_and_creates_a_member(self):
        response = self.client.get(reverse("admin:members_member_add"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Before you save")
        self.assertContains(response, "REGISTRATION CHECKLIST")
        self.assertContains(response, "selected-plan.svg")
        self.assertContains(response, "members/member-forms.js")
        self.assertContains(response, "Email address (optional)")
        self.assertContains(response, "4900")
        self.assertContains(response, "Payment method")
        self.assertContains(response, "Card")
        self.assertContains(response, "Cash")
        self.assertContains(response, "Other")
        self.assertNotContains(response, 'name="remaining_days"')

        response = self.client.post(
            reverse("admin:members_member_add"),
            {
                "name": "Aarav Sharma",
                "phone": "+91 90000 01001",
                "email": "aarav@example.com",
                "plan_duration": "3 months",
                "paid_amount": "3500",
                "payment_method": "cash",
                "_save": "Save",
            },
        )

        self.assertRedirects(
            response,
            reverse("dashboard"),
            fetch_redirect_response=False,
        )
        member = Member.objects.get(email="aarav@example.com")
        self.assertEqual(member.remaining_days, 90)
        self.assertEqual(
            member.membership_ends_at,
            timezone.localdate() + timedelta(days=90),
        )
        self.assertEqual(member.total_fee, Decimal("4900"))
        self.assertEqual(member.paid_amount, Decimal("3500"))
        self.assertEqual(member.remaining_amount, Decimal("1400"))
        self.assertEqual(member.payment_method, "cash")
        self.assertEqual(member.plans_taken, 1)

    def test_add_member_rejects_payment_over_plan_total(self):
        response = self.client.post(
            reverse("admin:members_member_add"),
            {
                "name": "Aarav Sharma",
                "phone": "+91 90000 01001",
                "email": "aarav@example.com",
                "plan_duration": "3 months",
                "paid_amount": "4901",
                "payment_method": "card",
                "_save": "Save",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Paid amount cannot exceed")
        self.assertFalse(Member.objects.filter(email="aarav@example.com").exists())

    def test_paid_amount_requires_a_payment_method(self):
        response = self.client.post(
            reverse("admin:members_member_add"),
            {
                "name": "Aarav Sharma",
                "phone": "+91 90000 01001",
                "email": "aarav@example.com",
                "plan_duration": "3 months",
                "paid_amount": "1000",
                "payment_method": "",
                "_save": "Save",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a payment method")
        self.assertFalse(Member.objects.filter(email="aarav@example.com").exists())

    def test_members_can_be_added_without_email_addresses(self):
        for index in range(2):
            response = self.client.post(
                reverse("admin:members_member_add"),
                {
                    "name": f"Member {index}",
                    "phone": "",
                    "email": "",
                    "plan_duration": "3 months",
                    "paid_amount": "0",
                    "payment_method": "",
                    "_save": "Save",
                },
            )
            self.assertRedirects(
                response,
                reverse("dashboard"),
                fetch_redirect_response=False,
            )

        self.assertEqual(Member.objects.filter(email__isnull=True).count(), 2)

    def test_one_year_plan_uses_its_fixed_price_and_duration(self):
        response = self.client.post(
            reverse("admin:members_member_add"),
            {
                "name": "Aarav Sharma",
                "phone": "+91 90000 01001",
                "email": "aarav@example.com",
                "plan_duration": "1 year",
                "paid_amount": "0",
                "payment_method": "",
                "_save": "Save",
            },
        )

        self.assertRedirects(
            response,
            reverse("dashboard"),
            fetch_redirect_response=False,
        )
        member = Member.objects.get(email="aarav@example.com")
        self.assertEqual(member.total_fee, Decimal("14000"))
        self.assertEqual(member.remaining_amount, Decimal("14000"))
        self.assertEqual(member.remaining_days, 365)

    def test_edit_and_delete_pages_preserve_member_admin_actions(self):
        member = Member.objects.create(
            name="Aarav Sharma",
            email="aarav@example.com",
            phone="+91 90000 01001",
            plan_duration="3 months",
            membership_ends_at=timezone.localdate() + timedelta(days=28),
            total_fee=Decimal("4900"),
            paid_amount=Decimal("1400"),
            payment_method="cash",
            plans_taken=3,
        )
        change_url = reverse("admin:members_member_change", args=[member.pk])
        delete_url = reverse("admin:members_member_delete", args=[member.pk])

        edit_response = self.client.get(change_url)

        self.assertEqual(edit_response.status_code, 200)
        self.assertContains(edit_response, "CURRENT MEMBERSHIP")
        self.assertContains(edit_response, "Update payment details")
        self.assertContains(edit_response, "3500")

        edit_response = self.client.post(
            change_url,
            {
                "name": "Aarav Sharma",
                "phone": "+91 90000 01001",
                "email": "aarav@example.com",
                "plan_duration": "6 months",
                "paid_amount": "2000",
                "payment_method": "card",
                "_save": "Save",
            },
        )

        self.assertRedirects(
            edit_response,
            reverse("dashboard"),
            fetch_redirect_response=False,
        )
        member.refresh_from_db()
        self.assertEqual(member.plan_duration, "6 months")
        self.assertEqual(member.remaining_days, 180)
        self.assertEqual(
            member.membership_ends_at,
            timezone.localdate() + timedelta(days=180),
        )
        self.assertEqual(member.total_fee, Decimal("8000"))
        self.assertEqual(member.paid_amount, Decimal("2000"))
        self.assertEqual(member.remaining_amount, Decimal("6000"))
        self.assertEqual(member.payment_method, "card")
        self.assertEqual(member.plans_taken, 3)

        delete_response = self.client.get(delete_url)

        self.assertEqual(delete_response.status_code, 200)
        self.assertContains(delete_response, "Delete this member?")
        self.assertContains(delete_response, "This cannot be undone.")

        delete_response = self.client.post(delete_url, {"post": "yes"})

        self.assertRedirects(
            delete_response,
            reverse("dashboard"),
            fetch_redirect_response=False,
        )
        self.assertFalse(Member.objects.filter(pk=member.pk).exists())

    def test_dashboard_summarizes_members_and_filters_expiring_members(self):
        Member.objects.create(
            name="Soon",
            email="soon@example.com",
            phone="+91 90000 00001",
            membership_ends_at=timezone.localdate() + timedelta(days=4),
            total_fee=Decimal("4900"),
            paid_amount=Decimal("3650"),
        )
        Member.objects.create(
            name="Active",
            email="active@example.com",
            membership_ends_at=timezone.localdate() + timedelta(days=30),
            total_fee=Decimal("4900"),
            paid_amount=Decimal("4900"),
        )

        response = self.client.get(
            reverse("dashboard"),
            {"filter": "expiring"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Cache-Control"],
            "max-age=0, no-cache, no-store, must-revalidate, private",
        )
        self.assertEqual(response.context["total_members"], 2)
        self.assertEqual(response.context["expiring_members"], 1)
        self.assertEqual(response.context["unpaid_memberships"], 1)
        self.assertEqual(response.context["total_fees"], Decimal("1250"))
        self.assertEqual(
            [member.name for member in response.context["page_obj"]],
            ["Soon"],
        )

    def test_paid_filter_lists_fully_paid_members_and_shows_paid_balance(self):
        Member.objects.create(
            name="Paid member",
            email="paid@example.com",
            total_fee=Decimal("4900"),
            paid_amount=Decimal("4900"),
        )
        Member.objects.create(
            name="Pending member",
            email="pending@example.com",
            total_fee=Decimal("4900"),
            paid_amount=Decimal("1200"),
        )
        Member.objects.create(
            name="No-fee legacy member",
            email="legacy@example.com",
        )

        response = self.client.get(reverse("dashboard"), {"filter": "paid"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["current_filter"], "paid")
        self.assertEqual(
            [member.name for member in response.context["page_obj"]],
            ["Paid member"],
        )
        self.assertContains(response, "Paid members")
        self.assertContains(response, 'class="paid-value"')
        self.assertContains(response, 'class="paid-label">Paid</span>')

    def test_export_returns_an_excel_workbook(self):
        Member.objects.create(name="Alex", email="alex@example.com")

        response = self.client.get(reverse("export_members"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertIn("gym-members.xlsx", response["Content-Disposition"])
        workbook = load_workbook(BytesIO(response.content), read_only=True)
        self.assertEqual(workbook.active["A1"].value, "Member")
        self.assertEqual(workbook.active["A2"].value, "Alex")
        self.assertEqual(workbook.active["H1"].value, "Payment method")

    def test_dashboard_redirects_unauthenticated_visitors_to_admin_login(self):
        self.client.logout()

        response = self.client.get(reverse("dashboard"))

        self.assertRedirects(
            response,
            f"{reverse('admin:login')}?next={reverse('dashboard')}",
            fetch_redirect_response=False,
        )

    def test_admin_index_redirects_to_member_log(self):
        response = self.client.get("/admin/")

        self.assertRedirects(
            response,
            reverse("dashboard"),
            fetch_redirect_response=False,
        )

    def test_authenticated_back_navigation_cannot_open_admin_login_or_index(self):
        response = self.client.get(reverse("admin:login"), follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "members/dashboard.html")

    def test_dashboard_rejects_authenticated_non_staff_users(self):
        user = get_user_model().objects.create_user(
            username="member",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 302)
