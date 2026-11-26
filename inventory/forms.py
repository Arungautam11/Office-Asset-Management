from django import forms
from .models import Asset, Employee, Assignment, Verification, VerificationItem, Maintenance, Department

class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput): field.widget.attrs["class"] = "form-check-input"
            else: field.widget.attrs["class"] = (field.widget.attrs.get("class", "") + " form-control").strip()
            if isinstance(field.widget, forms.DateInput): field.widget.attrs["type"] = "date"
            if isinstance(field.widget, forms.Select): field.widget.attrs["class"] = "form-select"

class AssetForm(StyledModelForm):
    class Meta:
        model = Asset
        exclude = ["asset_id", "created_at", "updated_at"]
        widgets = {"purchase_date": forms.DateInput(), "warranty_expiry": forms.DateInput(), "description": forms.Textarea(attrs={"rows": 3})}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.assignments.filter(is_active=True).exists():
            self.fields["status"].disabled = True
            self.fields["status"].help_text = "This asset is assigned. Return it from Assignments before changing its status."
class EmployeeForm(StyledModelForm):
    class Meta: model = Employee; exclude = ["employee_id", "created_at"]
class DepartmentForm(StyledModelForm):
    class Meta: model = Department; fields = ["name"]
class AssignmentForm(StyledModelForm):
    class Meta: model = Assignment; fields = ["asset", "employee", "assigned_at", "handover_remarks"]; widgets = {"assigned_at": forms.DateInput()}
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs); self.fields["asset"].queryset = Asset.objects.filter(status="Available")
class VerificationForm(StyledModelForm):
    class Meta: model = Verification; fields = ["title", "department", "verification_date"]; widgets = {"verification_date": forms.DateInput()}
class MaintenanceForm(StyledModelForm):
    class Meta:
        model = Maintenance; exclude = ["created_by", "created_at"]
        widgets = {"service_date": forms.DateInput(), "completed_date": forms.DateInput(), "notes": forms.Textarea(attrs={"rows": 3})}
class VerificationItemForm(StyledModelForm):
    class Meta: model = VerificationItem; fields = ["status", "remarks"]

