from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("inventory", "0001_initial")]
    operations = [
        migrations.AlterField(
            model_name="user",
            name="role",
            field=models.CharField(choices=[("admin", "Administrator"), ("staff", "Staff member"), ("user", "Standard user")], default="user", max_length=10),
        ),
    ]
