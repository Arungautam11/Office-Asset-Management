import csv
from datetime import date
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, F, Q
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import AssetForm, EmployeeForm, DepartmentForm, AssignmentForm, VerificationForm, VerificationItemForm, MaintenanceForm
from .models import Asset, Employee, Department, Assignment, Verification, VerificationItem, Maintenance, Activity
from .csv_imports import import_assets, import_employees
from functools import wraps


def log(request, action, details):
    Activity.objects.create(actor=request.user, action=action, details=details)

def can_edit(user):
    return user.is_authenticated and (user.is_superuser or user.role in {"admin", "staff"})

def staff_required(view):
    @wraps(view)
    @login_required
    def wrapped(request, *args, **kwargs):
        if not can_edit(request.user): raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped

@login_required
def dashboard(request):
    today = date.today()
    hour = timezone.localtime().hour
    greeting = "Good morning" if 5 <= hour < 12 else "Good afternoon" if 12 <= hour < 17 else "Good evening"
    display_name = request.user.get_short_name().strip() or request.user.email.partition("@")[0].replace(".", " ").replace("_", " ").title()
    context = {"total_assets": Asset.objects.count(), "assigned": Asset.objects.filter(status="Assigned").count(),
        "available": Asset.objects.filter(status="Available").count(), "damaged": Asset.objects.filter(status="Damaged").count(),
        "maintenance_count": Asset.objects.filter(status="Under Maintenance").count(), "employees": Employee.objects.filter(employment_status="active").count(),
        "department_data": Employee.objects.values(department_name=F("department__name")).annotate(asset_count=Count("assignments", filter=Q(assignments__is_active=True))).order_by("department_name"),
        "category_data": Asset.objects.values("category").annotate(count=Count("id")).order_by("category"),
        "recent_assets": Asset.objects.order_by("-created_at")[:6], "activities": Activity.objects.select_related("actor")[:8],
        "expiring": Asset.objects.filter(warranty_expiry__range=(today, date(today.year+1, today.month, min(today.day, 28)))).order_by("warranty_expiry")[:5],
        "greeting": greeting, "display_name": display_name}
    return render(request, "inventory/dashboard.html", context)

@login_required
def asset_list(request):
    qs = Asset.objects.all(); query = request.GET.get("q", "").strip()
    if query: qs = qs.filter(Q(asset_id__icontains=query)|Q(name__icontains=query)|Q(serial_number__icontains=query)|Q(brand__icontains=query))
    if request.GET.get("status"): qs = qs.filter(status=request.GET["status"])
    if request.GET.get("category"): qs = qs.filter(category=request.GET["category"])
    ordering = request.GET.get("sort", "-created_at")
    if ordering.lstrip("-") in {"name", "asset_id", "category", "status", "purchase_date", "created_at"}: qs = qs.order_by(ordering)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "inventory/asset_list.html", {"assets": page, "query": query, "statuses": Asset.STATUSES, "categories": Asset.CATEGORIES})

@login_required
def asset_detail(request, pk): return render(request, "inventory/asset_detail.html", {"asset": get_object_or_404(Asset, pk=pk)})

@login_required
def asset_qr(request, pk):
    import qrcode
    from io import BytesIO
    asset = get_object_or_404(Asset, pk=pk)
    image = qrcode.make(request.build_absolute_uri(f"/assets/{asset.pk}/"))
    output = BytesIO(); image.save(output, format="PNG")
    return HttpResponse(output.getvalue(), content_type="image/png")

@staff_required
def asset_create(request):
    form = AssetForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        asset = form.save(); log(request, "Asset added", f"{asset.asset_id} · {asset.name}"); messages.success(request, "Asset created."); return redirect("asset_detail", pk=asset.pk)
    return render(request, "inventory/form.html", {"form": form, "title": "Add asset"})

@staff_required
def asset_import(request):
    errors = []
    if request.method == "POST":
        upload = request.FILES.get("csv_file")
        if not upload:
            errors = ["Choose a CSV file to upload."]
        else:
            try:
                count, errors = import_assets(upload)
            except ValueError as exc:
                count, errors = 0, [str(exc)]
            if count:
                log(request, "Assets imported", f"{count} assets added from CSV")
                messages.success(request, f"{count} assets imported successfully.")
                return redirect("asset_list")
    return render(request, "inventory/csv_import.html", {"title": "Import assets", "kind": "assets", "errors": errors,
        "required_columns": "name, category", "optional_columns": "asset_id, brand, model, serial_number, service_tag, processor, ram, operating_system, installed_software, purchase_date, purchase_cost, vendor, invoice_number, warranty_expiry, condition, status, location, description"})

@staff_required
def asset_edit(request, pk):
    asset = get_object_or_404(Asset, pk=pk); form = AssetForm(request.POST or None, request.FILES or None, instance=asset)
    if form.is_valid(): form.save(); log(request, "Asset updated", f"{asset.asset_id} · {asset.name}"); messages.success(request, "Asset updated."); return redirect("asset_detail", pk=pk)
    return render(request, "inventory/form.html", {"form": form, "title": "Edit asset"})

@staff_required
def asset_delete(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    if request.method == "POST":
        label = asset.asset_id
        try: asset.delete(); log(request, "Asset deleted", label); messages.success(request, "Asset deleted.")
        except Exception: messages.error(request, "This asset has history and cannot be deleted. Retire it instead.")
    return redirect("asset_list")

@login_required
def employee_list(request):
    qs = Employee.objects.select_related("department").all(); q = request.GET.get("q", "").strip(); selected_department = request.GET.get("department", "")
    selected_department_id = int(selected_department) if selected_department.isdigit() else None
    if q: qs = qs.filter(Q(name__icontains=q)|Q(employee_id__icontains=q)|Q(department__name__icontains=q)|Q(email__icontains=q))
    if selected_department_id: qs = qs.filter(department_id=selected_department_id)
    departments = Department.objects.annotate(employee_count=Count("employees")).order_by("name")
    return render(request, "inventory/employee_list.html", {"employees": qs, "query": q, "departments": departments, "selected_department_id": selected_department_id, "total_employee_count": Employee.objects.count()})

@staff_required
def department_list(request):
    form = DepartmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        department = form.save(); log(request, "Department added", department.name); messages.success(request, f"{department.name} department added."); return redirect("department_list")
    departments = Department.objects.annotate(employee_count=Count("employees"))
    return render(request, "inventory/department_list.html", {"form": form, "departments": departments})

@staff_required
def department_edit(request, pk):
    department = get_object_or_404(Department, pk=pk); form = DepartmentForm(request.POST or None, instance=department)
    if form.is_valid():
        form.save(); messages.success(request, "Department updated."); return redirect("department_list")
    return render(request, "inventory/form.html", {"form": form, "title": "Edit department"})

@staff_required
@require_POST
def department_delete(request, pk):
    department = get_object_or_404(Department, pk=pk)
    if department.employees.exists(): messages.error(request, "This department still has employees assigned to it.")
    else: department.delete(); messages.success(request, "Department deleted.")
    return redirect("department_list")

@staff_required
def employee_create(request):
    form = EmployeeForm(request.POST or None)
    if form.is_valid():
        e=form.save(); log(request,"Employee added",f"{e.name} · {e.employee_id}"); messages.success(request,"Employee created."); return redirect("employee_list")
    return render(request,"inventory/form.html",{"form":form,"title":"Add employee"})

@staff_required
def employee_import(request):
    errors = []
    if request.method == "POST":
        upload = request.FILES.get("csv_file")
        if not upload:
            errors = ["Choose a CSV file to upload."]
        else:
            try:
                count, errors = import_employees(upload)
            except ValueError as exc:
                count, errors = 0, [str(exc)]
            if count:
                log(request, "Employees imported", f"{count} employees added from CSV")
                messages.success(request, f"{count} employees imported successfully.")
                return redirect("employee_list")
    return render(request, "inventory/csv_import.html", {"title": "Import employees", "kind": "employees", "errors": errors,
        "required_columns": "name, email, department", "optional_columns": "employee_id, contact_number, designation, location, employment_status"})

@staff_required
def employee_edit(request, pk):
    employee=get_object_or_404(Employee,pk=pk); form=EmployeeForm(request.POST or None,instance=employee)
    if form.is_valid(): form.save(); messages.success(request,"Employee updated."); return redirect("employee_list")
    return render(request,"inventory/form.html",{"form":form,"title":"Edit employee"})

@staff_required
@require_POST
def employee_delete(request, pk):
    employee=get_object_or_404(Employee,pk=pk)
    if employee.assignments.exists():
        messages.error(request,"This employee has assignment history. Mark the employee inactive instead.")
    else:
        employee.delete(); messages.success(request,"Employee removed.")
    return redirect("employee_list")

@login_required
def assignment_list(request): return render(request,"inventory/assignment_list.html",{"assignments":Assignment.objects.select_related("asset","employee","assigned_by")})

@staff_required
def assignment_create(request):
    form=AssignmentForm(request.POST or None)
    if form.is_valid():
        assignment=form.save(commit=False); assignment.assigned_by=request.user; asset=assignment.asset
        if asset.status != "Available": form.add_error("asset","This asset is no longer available.")
        else:
            try:
                with transaction.atomic():
                    assignment.save(); asset.status="Assigned"; asset.save(update_fields=["status"])
            except IntegrityError:
                form.add_error("asset", "This asset already has an active assignment.")
            else:
                log(request,"Asset assigned",f"{asset.asset_id} → {assignment.employee.name}"); messages.success(request,"Asset assigned."); return redirect("assignment_list")
    return render(request,"inventory/form.html",{"form":form,"title":"Assign asset"})

@staff_required
@require_POST
def return_asset(request, pk):
    assignment=get_object_or_404(Assignment,pk=pk,is_active=True); assignment.is_active=False; assignment.returned_at=timezone.localdate(); assignment.return_remarks=request.POST.get("remarks",""); assignment.save()
    assignment.asset.status="Available"; assignment.asset.save(update_fields=["status"]); log(request,"Asset returned",f"{assignment.asset.asset_id} ← {assignment.employee.name}"); messages.success(request,"Asset returned and is now available."); return redirect("assignment_list")

@login_required
def receipt(request, pk): return render(request,"inventory/receipt.html",{"assignment":get_object_or_404(Assignment.objects.select_related("asset","employee"),pk=pk)})

@login_required
def verification_list(request):
    verifications = Verification.objects.annotate(
        total_assets=Count("items"),
        pending_count=Count("items", filter=Q(items__status="pending")),
        verified_count=Count("items", filter=Q(items__status="verified")),
        not_found_count=Count("items", filter=Q(items__status="not_found")),
        damaged_count=Count("items", filter=Q(items__status="damaged")),
        location_mismatch_count=Count("items", filter=Q(items__status="location_mismatch")),
    ).order_by("-verification_date", "-created_at")
    return render(request, "inventory/verification_list.html", {"verifications": verifications})

@staff_required
def verification_create(request):
    form=VerificationForm(request.POST or None)
    if form.is_valid():
        v=form.save(commit=False); v.created_by=request.user; v.save(); assets=Asset.objects.all()
        if v.department_id: assets=assets.filter(assignments__is_active=True,assignments__employee__department=v.department).distinct()
        for a in assets: VerificationItem.objects.get_or_create(verification=v,asset=a)
        log(request,"Verification started",v.title); return redirect("verification_detail",pk=v.pk)
    return render(request,"inventory/form.html",{"form":form,"title":"New verification"})

@login_required
def verification_detail(request, pk):
    verification=get_object_or_404(Verification.objects.prefetch_related("items__asset"),pk=pk)
    if request.method=="POST":
        if not can_edit(request.user): raise PermissionDenied
        item=get_object_or_404(VerificationItem,pk=request.POST.get("item_id"),verification=verification); form=VerificationItemForm(request.POST,instance=item)
        if form.is_valid(): item=form.save(commit=False); item.checked_at=timezone.now(); item.save(); messages.success(request,"Verification saved.")
        return redirect("verification_detail",pk=pk)
    return render(request,"inventory/verification_detail.html",{"verification":verification,"verification_choices":Verification.STATUS})

@login_required
def maintenance_list(request): return render(request,"inventory/maintenance_list.html",{"records":Maintenance.objects.select_related("asset")})

@staff_required
def maintenance_create(request):
    form=MaintenanceForm(request.POST or None)
    if form.is_valid():
        m=form.save(commit=False); m.created_by=request.user; m.save()
        if m.status!="completed": m.asset.status="Under Maintenance"; m.asset.save(update_fields=["status"])
        log(request,"Maintenance recorded",f"{m.asset.asset_id} · {m.title}"); messages.success(request,"Maintenance record added."); return redirect("maintenance_list")
    return render(request,"inventory/form.html",{"form":form,"title":"Add maintenance record"})

@login_required
def reports(request):
    kinds={"assets":Asset.objects.all(),"available":Asset.objects.filter(status="Available"),"assigned":Asset.objects.filter(status="Assigned"),"damaged":Asset.objects.filter(Q(status="Damaged")|Q(condition="Damaged")),"missing":Asset.objects.filter(verificationitem__status="not_found").distinct(),"warranty":Asset.objects.filter(warranty_expiry__gte=date.today()).order_by("warranty_expiry")}
    kind=request.GET.get("type","assets"); qs=kinds.get(kind,kinds["assets"])
    if request.GET.get("format")=="csv":
        response=HttpResponse(content_type="text/csv"); response["Content-Disposition"]=f"attachment; filename={kind}-assets.csv"; writer=csv.writer(response)
        writer.writerow(["Asset ID","Name","Category","Brand","Model","Serial","Status","Condition","Location","Warranty expiry"])
        for a in qs: writer.writerow([a.asset_id,a.name,a.category,a.brand,a.model,a.serial_number,a.status,a.condition,a.location,a.warranty_expiry or ""])
        return response
    if request.GET.get("format")=="xlsx":
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        book=Workbook(); sheet=book.active; sheet.title="Asset Register"
        sheet.append(["Asset ID","Name","Category","Brand","Model","Serial","Status","Condition","Location","Warranty expiry"])
        for cell in sheet[1]: cell.font=Font(bold=True,color="FFFFFF"); cell.fill=PatternFill("solid",fgColor="4263EB")
        for a in qs: sheet.append([a.asset_id,a.name,a.category,a.brand,a.model,a.serial_number,a.status,a.condition,a.location,str(a.warranty_expiry or "")])
        response=HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"); response["Content-Disposition"]=f"attachment; filename={kind}-assets.xlsx"; book.save(response); return response
    if request.GET.get("format")=="pdf":
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        response=HttpResponse(content_type="application/pdf"); response["Content-Disposition"]=f"attachment; filename={kind}-assets.pdf"
        doc=SimpleDocTemplate(response,pagesize=landscape(A4),title=f"Office Assets · {kind.title()} report",author="Office Assets"); rows=[["Asset ID","Name","Category","Brand / model","Serial","Status","Location","Warranty"]]
        for a in qs: rows.append([a.asset_id,a.name,a.category,f"{a.brand} {a.model}",a.serial_number,a.status,a.location,str(a.warranty_expiry or "")])
        table=Table(rows,repeatRows=1); table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#4263eb")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("GRID",(0,0),(-1,-1),.3,colors.HexColor("#d8deea")),("FONTSIZE",(0,0),(-1,-1),8),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f5f7fb")])]))
        def draw_footer(canvas, document):
            canvas.saveState()
            canvas.setStrokeColor(colors.HexColor("#d8deea"))
            canvas.setLineWidth(.5)
            canvas.line(36, 34, landscape(A4)[0] - 36, 34)
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.HexColor("#778397"))
            canvas.drawCentredString(landscape(A4)[0] / 2, 20, "Designed & Developed by Arun Gautam")
            canvas.restoreState()
        doc.build([Paragraph(f"Office Assets · {kind.title()} report",getSampleStyleSheet()["Title"]),Spacer(1,12),table],onFirstPage=draw_footer,onLaterPages=draw_footer); return response
    return render(request,"inventory/reports.html",{"assets":qs,"kind":kind})

@login_required
def global_search(request):
    q=request.GET.get("q","").strip()
    return redirect("asset_list") if not q else render(request,"inventory/search.html",{"query":q,"assets":Asset.objects.filter(Q(asset_id__icontains=q)|Q(name__icontains=q)|Q(serial_number__icontains=q)),"employees":Employee.objects.filter(Q(name__icontains=q)|Q(employee_id__icontains=q)|Q(email__icontains=q)|Q(department__name__icontains=q))})

@login_required
@require_POST
def set_theme(request):
    theme = request.POST.get("theme", "light")
    valid_themes = {"light", "dark", "jet", "jet-purple", "jet-cyan", "jet-rose", "jet-emerald"}
    theme = theme if theme in valid_themes else "light"
    request.user.appearance_theme = theme
    request.user.save(update_fields=["appearance_theme"])
    request.session["theme"] = theme
    referrer = request.META.get("HTTP_REFERER", "")
    if referrer and url_has_allowed_host_and_scheme(referrer, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(referrer)
    return redirect("dashboard")
