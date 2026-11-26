from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("inventory", "0003_user_appearance_theme")]
    operations = [
        migrations.AddField(model_name="asset", name="computer_name", field=models.CharField(blank=True, max_length=100, verbose_name="Computer Name")),
        migrations.AddField(model_name="asset", name="service_tag", field=models.CharField(blank=True, max_length=100, verbose_name="Service Tag")),
        migrations.AddField(model_name="asset", name="processor", field=models.CharField(blank=True, max_length=150, verbose_name="Processor")),
        migrations.AddField(model_name="asset", name="ram", field=models.CharField(blank=True, max_length=80, verbose_name="RAM")),
        migrations.AddField(model_name="asset", name="operating_system", field=models.CharField(blank=True, max_length=120, verbose_name="Operating System")),
        migrations.AddField(model_name="asset", name="installed_software", field=models.TextField(blank=True, verbose_name="Installed Software")),
    ]
