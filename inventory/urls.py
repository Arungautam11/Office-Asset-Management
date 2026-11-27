from django.urls import path
from . import views
urlpatterns = [
 path("",views.dashboard,name="dashboard"), path("assets/",views.asset_list,name="asset_list"), path("assets/import/",views.asset_import,name="asset_import"), path("assets/new/",views.asset_create,name="asset_create"), path("assets/<int:pk>/",views.asset_detail,name="asset_detail"), path("assets/<int:pk>/qr/",views.asset_qr,name="asset_qr"), path("assets/<int:pk>/edit/",views.asset_edit,name="asset_edit"), path("assets/<int:pk>/delete/",views.asset_delete,name="asset_delete"),
 path("employees/",views.employee_list,name="employee_list"), path("employees/import/",views.employee_import,name="employee_import"), path("employees/new/",views.employee_create,name="employee_create"), path("employees/<int:pk>/edit/",views.employee_edit,name="employee_edit"), path("employees/<int:pk>/delete/",views.employee_delete,name="employee_delete"),
 path("departments/",views.department_list,name="department_list"), path("departments/<int:pk>/edit/",views.department_edit,name="department_edit"), path("departments/<int:pk>/delete/",views.department_delete,name="department_delete"),
 path("assignments/",views.assignment_list,name="assignment_list"), path("assignments/new/",views.assignment_create,name="assignment_create"), path("assignments/<int:pk>/return/",views.return_asset,name="return_asset"), path("assignments/<int:pk>/receipt/",views.receipt,name="receipt"),
 path("verifications/",views.verification_list,name="verification_list"), path("verifications/new/",views.verification_create,name="verification_create"), path("verifications/<int:pk>/",views.verification_detail,name="verification_detail"),
 path("maintenance/",views.maintenance_list,name="maintenance_list"), path("maintenance/new/",views.maintenance_create,name="maintenance_create"), path("reports/",views.reports,name="reports"), path("search/",views.global_search,name="global_search"), path("theme/",views.set_theme,name="set_theme"),
]
