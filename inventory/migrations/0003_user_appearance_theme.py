from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("inventory", "0002_user_role_staff")]
    operations = [
        migrations.AddField(
            model_name="user",
            name="appearance_theme",
            field=models.CharField(choices=[("light", "Light"), ("dark", "Dark"), ("jet", "Jet · Purple"), ("jet-purple", "Jet · Purple"), ("jet-cyan", "Jet · Cyan"), ("jet-rose", "Jet · Rose"), ("jet-emerald", "Jet · Emerald")], default="light", max_length=16),
        ),
    ]
