from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("annuaire", "0002_alter_confirmationfiche_unique_together_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="admintotp",
            name="dernier_pas",
            field=models.BigIntegerField(default=0),
        ),
    ]
