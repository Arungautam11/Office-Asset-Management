from django.db import migrations, models
import django.db.models.deletion


def map_existing_departments(apps, schema_editor):
    Verification = apps.get_model("inventory", "Verification")
    Department = apps.get_model("inventory", "Department")
    for verification in Verification.objects.exclude(department="").iterator():
        department, _ = Department.objects.get_or_create(name=verification.department)
        Verification.objects.filter(pk=verification.pk).update(department_ref_id=department.pk)


class Migration(migrations.Migration):

    dependencies = [
        ("inventory", "0007_merge_20261126_1130"),
    ]

    operations = [
        migrations.AddField(
            model_name="verification",
            name="department_ref",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="verifications",
                to="inventory.department",
            ),
        ),
        migrations.RunPython(map_existing_departments, migrations.RunPython.noop),
        migrations.RemoveField(model_name="verification", name="department"),
        migrations.RenameField(
            model_name="verification",
            old_name="department_ref",
            new_name="department",
        ),
    ]
