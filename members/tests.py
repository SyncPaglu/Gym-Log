from django.test import TestCase

from .models import Member


class MemberModelTests(TestCase):
    def test_member_defaults_and_string_representation(self):
        member = Member.objects.create(name="Alex Member", email="alex@example.com")

        self.assertTrue(member.is_active)
        self.assertEqual(str(member), "Alex Member")
        self.assertIsNotNone(member.joined_at)
