from django.contrib import admin
from django.urls import path, re_path

from members import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("members/export/", views.export_members, name="export_members"),
    re_path(r"^admin/$", views.admin_index, name="admin-index"),
    path("admin/", admin.site.urls),
]
