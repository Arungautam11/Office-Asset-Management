from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("inventory", "0004_asset_computer_specs")]
    operations = [
        migrations.RemoveField(model_name="asset", name="computer_name"),
        migrations.AlterField(model_name="asset", name="name", field=models.CharField(max_length=150, verbose_name="Device Name")),
    ]
