import io
from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import render
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .models import Member


PAGE_SIZE = 7
EXPIRING_WITHIN_DAYS = 7


@staff_member_required(login_url="admin:login")
def dashboard(request):
    members = Member.objects.all().order_by("name", "pk")
    query = request.GET.get("q", "").strip()
    current_filter = request.GET.get("filter", "all")

    if query:
        members = members.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
        )

    if current_filter == "expiring":
        members = members.filter(
            is_active=True,
            remaining_days__gt=0,
            remaining_days__lte=EXPIRING_WITHIN_DAYS,
        )
    elif current_filter == "pending":
        members = members.filter(remaining_fee__gt=0)
    else:
        current_filter = "all"

    paginator = Paginator(members, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    all_members = Member.objects.all()
    summary = all_members.aggregate(
        total_fees=Sum("remaining_fee"),
        memberships_taken=Sum("plans_taken"),
    )
    total_members = all_members.count()
    active_members = all_members.filter(is_active=True, remaining_days__gt=0).count()
    expired_members = total_members - active_members
    expiring_members = all_members.filter(
        is_active=True,
        remaining_days__gt=0,
        remaining_days__lte=EXPIRING_WITHIN_DAYS,
    ).count()
    unpaid_memberships = all_members.filter(remaining_fee__gt=0).count()

    return render(
        request,
        "members/dashboard.html",
        {
            "page_obj": page_obj,
            "query": query,
            "current_filter": current_filter,
            "total_members": total_members,
            "active_members": active_members,
            "expired_members": expired_members,
            "total_fees": summary["total_fees"] or Decimal("0"),
            "memberships_taken": summary["memberships_taken"] or 0,
            "expiring_members": expiring_members,
            "unpaid_memberships": unpaid_memberships,
            "record_count": paginator.count,
        },
    )


@staff_member_required(login_url="admin:login")
def export_members(request):
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Member log"
    worksheet.append(
        [
            "Member",
            "Email",
            "Contact no.",
            "Plan duration",
            "Days left",
            "Remaining fee (Rs)",
            "Plans taken",
            "Status",
        ]
    )
    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="382357")
        cell.alignment = Alignment(vertical="center")

    for member in Member.objects.all().order_by("name", "pk"):
        worksheet.append(
            [
                member.name,
                member.email,
                member.phone,
                member.plan_duration,
                member.remaining_days,
                float(member.remaining_fee),
                member.plans_taken,
                member.membership_status,
            ]
        )

    for column in worksheet.columns:
        column_letter = column[0].column_letter
        max_width = max(len(str(cell.value or "")) for cell in column)
        worksheet.column_dimensions[column_letter].width = min(max_width + 2, 32)
    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    output = io.BytesIO()
    workbook.save(output)
    response = HttpResponse(
        output.getvalue(),
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    )
    response["Content-Disposition"] = 'attachment; filename="gym-members.xlsx"'
    return response
