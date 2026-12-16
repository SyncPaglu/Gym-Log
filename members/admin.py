from django.contrib import admin

from .models import Member


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "joined_at", "is_active")
    search_fields = ("name", "email")
    list_filter = ("is_active",)
