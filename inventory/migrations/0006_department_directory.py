from django.db import migrations, models
import django.db.models.deletion

def copy_department_names(apps, schema_editor):
    Employee = apps.get_model("inventory", "Employee")
    Department = apps.get_model("inventory", "Department")
    for employee in Employee.objects.all().iterator():
        department, _ = Department.objects.get_or_create(name=employee.department or "Unassigned")
        employee.department_ref_id = department.pk
        employee.save(update_fields=["department_ref"])

def restore_department_names(apps, schema_editor):
    Employee = apps.get_model("inventory", "Employee")
    for employee in Employee.objects.select_related("department_ref").all().iterator():
        employee.department = employee.department_ref.name if employee.department_ref_id else "Unassigned"
        employee.save(update_fields=["department"])

class Migration(migrations.Migration):
    dependencies = [("inventory", "0005_remove_computer_name_device_name_label")]
    operations = [
        migrations.CreateModel(
            name="Department",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.AddField(
            model_name="employee",
            name="department_ref",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="employees", to="inventory.department"),
        ),
        migrations.RunPython(copy_department_names, restore_department_names),
        migrations.RemoveField(model_name="employee", name="department"),
        migrations.RenameField(model_name="employee", old_name="department_ref", new_name="department"),
        migrations.AlterField(
            model_name="employee",
            name="department",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="employees", to="inventory.department"),
        ),
    ]
