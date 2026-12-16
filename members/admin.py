from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import reverse

from .forms import MemberAdminForm
from .models import Member


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    form = MemberAdminForm
    change_form_template = "admin/members/member/change_form.html"
    delete_confirmation_template = "admin/members/member/delete_confirmation.html"
    fields = (
        "name",
        "phone",
        "email",
        "plan_duration",
        "total_fee",
        "paid_amount",
        "payment_method",
    )
    list_display = (
        "name",
        "email",
        "phone",
        "plan_duration",
        "remaining_days",
        "total_fee",
        "paid_amount",
        "payment_method",
        "remaining_amount",
        "plans_taken",
        "is_active",
    )
    search_fields = ("name", "email", "phone")
    list_filter = ("is_active",)

    def response_add(self, request, obj, post_url_continue=None):
        response = super().response_add(request, obj, post_url_continue)
        if "_popup" in request.POST:
            return response
        return HttpResponseRedirect(reverse("dashboard"))

    def response_change(self, request, obj):
        response = super().response_change(request, obj)
        if "_popup" in request.POST:
            return response
        return HttpResponseRedirect(reverse("dashboard"))

    def response_delete(self, request, obj_display, obj_id):
        response = super().response_delete(request, obj_display, obj_id)
        if "_popup" in request.POST:
            return response
        return HttpResponseRedirect(reverse("dashboard"))
