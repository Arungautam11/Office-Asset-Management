from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import BaseUserCreationForm
from .models import User, Asset, Employee, Department, Assignment, Verification, VerificationItem, Maintenance, Activity, CompanySettings

class EmailUserCreationForm(BaseUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "role")

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = EmailUserCreationForm
    ordering = ("email",); list_display = ("email", "first_name", "last_name", "role", "is_staff", "is_active"); list_editable = ("role", "is_active"); list_filter = ("role", "is_active")
    fieldsets = ((None, {"fields": ("email", "first_name", "last_name", "password")}), ("Preferences", {"fields": ("role", "appearance_theme")}), ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}))
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "first_name", "last_name", "role", "password1", "password2")} ),)
    search_fields = ("email", "first_name", "last_name"); filter_horizontal = ("groups", "user_permissions")

for model in [Asset, Employee, Department, Assignment, Verification, VerificationItem, Maintenance, Activity, CompanySettings]: admin.site.register(model)
