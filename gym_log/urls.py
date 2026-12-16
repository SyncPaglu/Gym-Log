from django.contrib import admin
from django.urls import path

from members import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("members/export/", views.export_members, name="export_members"),
    path("admin/", admin.site.urls),
]
