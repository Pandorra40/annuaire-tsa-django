from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("annuaire", "0003_admintotp_dernier_pas"),
    ]

    operations = [
        migrations.AddField(
            model_name="suggestionpraticien",
            name="motif_refus",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="suggestionassociation",
            name="motif_refus",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="suggestionlivre",
            name="motif_refus",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AlterField(
            model_name="signalement",
            name="statut",
            field=models.CharField(
                choices=[
                    ("ouvert", "À traiter"),
                    ("resolu", "Traité"),
                    ("ignore", "Écarté"),
                    ("traite", "Traité"),
                    ("rejete", "Rejeté"),
                ],
                default="ouvert",
                max_length=20,
            ),
        ),
        migrations.CreateModel(
            name="SuggestionPraticienEnAttente",
            fields=[],
            options={
                "verbose_name": "praticien en attente",
                "verbose_name_plural": "En attente",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.suggestionpraticien",),
        ),
        migrations.CreateModel(
            name="PraticienPublie",
            fields=[],
            options={
                "verbose_name": "praticien publié",
                "verbose_name_plural": "Publiés",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.praticien",),
        ),
        migrations.CreateModel(
            name="PraticienEnPause",
            fields=[],
            options={
                "verbose_name": "praticien en pause",
                "verbose_name_plural": "En pause",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.praticien",),
        ),
        migrations.CreateModel(
            name="SuggestionPraticienRefusee",
            fields=[],
            options={
                "verbose_name": "praticien refusé",
                "verbose_name_plural": "Refusés",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.suggestionpraticien",),
        ),
        migrations.CreateModel(
            name="PraticienAlerte",
            fields=[],
            options={
                "verbose_name": "alerte",
                "verbose_name_plural": "Alertes",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.praticien",),
        ),
        migrations.CreateModel(
            name="SuggestionAssociationEnAttente",
            fields=[],
            options={
                "verbose_name": "association en attente",
                "verbose_name_plural": "Associations en attente",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.suggestionassociation",),
        ),
        migrations.CreateModel(
            name="AssociationPubliee",
            fields=[],
            options={
                "verbose_name": "association publiée",
                "verbose_name_plural": "Associations publiées",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.association",),
        ),
        migrations.CreateModel(
            name="AssociationEnPause",
            fields=[],
            options={
                "verbose_name": "association en pause",
                "verbose_name_plural": "Associations en pause",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.association",),
        ),
        migrations.CreateModel(
            name="SuggestionAssociationRefusee",
            fields=[],
            options={
                "verbose_name": "association refusée",
                "verbose_name_plural": "Associations refusées",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.suggestionassociation",),
        ),
        migrations.CreateModel(
            name="SuggestionLivreEnAttente",
            fields=[],
            options={
                "verbose_name": "livre en attente",
                "verbose_name_plural": "Livres en attente",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.suggestionlivre",),
        ),
        migrations.CreateModel(
            name="LivrePublie",
            fields=[],
            options={
                "verbose_name": "livre publié",
                "verbose_name_plural": "Livres publiés",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.livre",),
        ),
        migrations.CreateModel(
            name="LivreMasque",
            fields=[],
            options={
                "verbose_name": "livre en pause",
                "verbose_name_plural": "Livres en pause",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.livre",),
        ),
        migrations.CreateModel(
            name="SuggestionLivreRefusee",
            fields=[],
            options={
                "verbose_name": "livre refusé",
                "verbose_name_plural": "Livres refusés",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.suggestionlivre",),
        ),
        migrations.CreateModel(
            name="SignalementATraiter",
            fields=[],
            options={
                "verbose_name": "signalement à traiter",
                "verbose_name_plural": "À traiter",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.signalement",),
        ),
        migrations.CreateModel(
            name="SignalementTraite",
            fields=[],
            options={
                "verbose_name": "signalement traité",
                "verbose_name_plural": "Traités",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("annuaire.signalement",),
        ),
    ]
