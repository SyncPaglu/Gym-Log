from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from .models import Member


class MemberModelTests(TestCase):
    def test_member_defaults_and_string_representation(self):
        member = Member.objects.create(name="Alex Member", email="alex@example.com")

        self.assertTrue(member.is_active)
        self.assertEqual(str(member), "Alex Member")
        self.assertIsNotNone(member.joined_at)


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

    def test_add_member_page_uses_the_registration_design_and_creates_a_member(self):
        response = self.client.get(reverse("admin:members_member_add"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Before you save")
        self.assertContains(response, "REGISTRATION CHECKLIST")
        self.assertContains(response, "selected-plan.svg")

        response = self.client.post(
            reverse("admin:members_member_add"),
            {
                "name": "Aarav Sharma",
                "phone": "+91 90000 01001",
                "email": "aarav@example.com",
                "plan_duration": "3 months",
                "remaining_days": "28",
                "remaining_fee": "3500",
                "_save": "Save",
            },
        )

        self.assertRedirects(
            response,
            reverse("dashboard"),
            fetch_redirect_response=False,
        )
        member = Member.objects.get(email="aarav@example.com")
        self.assertEqual(member.remaining_days, 28)
        self.assertEqual(member.plans_taken, 1)

    def test_add_member_rejects_days_beyond_the_selected_plan(self):
        response = self.client.post(
            reverse("admin:members_member_add"),
            {
                "name": "Aarav Sharma",
                "phone": "+91 90000 01001",
                "email": "aarav@example.com",
                "plan_duration": "3 months",
                "remaining_days": "91",
                "remaining_fee": "0",
                "_save": "Save",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Remaining days cannot exceed")
        self.assertFalse(Member.objects.filter(email="aarav@example.com").exists())

    def test_edit_and_delete_pages_preserve_member_admin_actions(self):
        member = Member.objects.create(
            name="Aarav Sharma",
            email="aarav@example.com",
            phone="+91 90000 01001",
            plan_duration="3 months",
            remaining_days=28,
            remaining_fee=Decimal("3500"),
            plans_taken=3,
        )
        change_url = reverse("admin:members_member_change", args=[member.pk])
        delete_url = reverse("admin:members_member_delete", args=[member.pk])

        edit_response = self.client.get(change_url)

        self.assertEqual(edit_response.status_code, 200)
        self.assertContains(edit_response, "CURRENT MEMBERSHIP")
        self.assertContains(edit_response, "Record a payment")

        edit_response = self.client.post(
            change_url,
            {
                "name": "Aarav Sharma",
                "phone": "+91 90000 01001",
                "email": "aarav@example.com",
                "plan_duration": "6 months",
                "remaining_days": "60",
                "remaining_fee": "1200",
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
        self.assertEqual(member.remaining_days, 60)
        self.assertEqual(member.remaining_fee, Decimal("1200"))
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
            remaining_days=4,
            remaining_fee=Decimal("1250"),
        )
        Member.objects.create(
            name="Active",
            email="active@example.com",
            remaining_days=30,
            remaining_fee=Decimal("0"),
        )

        response = self.client.get(
            reverse("dashboard"),
            {"filter": "expiring"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_members"], 2)
        self.assertEqual(response.context["expiring_members"], 1)
        self.assertEqual(response.context["unpaid_memberships"], 1)
        self.assertEqual(
            [member.name for member in response.context["page_obj"]],
            ["Soon"],
        )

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

    def test_dashboard_redirects_unauthenticated_visitors_to_admin_login(self):
        self.client.logout()

        response = self.client.get(reverse("dashboard"))

        self.assertRedirects(
            response,
            f"{reverse('admin:login')}?next={reverse('dashboard')}",
            fetch_redirect_response=False,
        )

    def test_dashboard_rejects_authenticated_non_staff_users(self):
        user = get_user_model().objects.create_user(
            username="member",
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 302)
