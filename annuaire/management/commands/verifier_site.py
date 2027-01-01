"""Contrôle local : écriture annulée, dossier de la base, migrations."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor

from annuaire.models import SuggestionPraticien

NOM_TEST = "Verification site"


class Command(BaseCommand):
    help = "Vérifie la base, le dossier SQLite et les migrations. N'envoie aucune notification."

    def handle(self, *args, **options):
        try:
            self._migrations()
            self._dossier_inscriptible()
            self._suggestion_annulee()
        except Exception as exc:
            self.stderr.write(str(exc))
            sys.exit(1)
        self.stdout.write("OK")

    def _migrations(self) -> None:
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if plan:
            noms = ", ".join(f"{migration.app_label}.{migration.name}" for migration, _backwards in plan)
            raise RuntimeError(f"Migrations non appliquées : {noms}")

    def _dossier_inscriptible(self) -> None:
        dossier = Path(settings.DATABASES["default"]["NAME"]).resolve().parent
        if not dossier.is_dir():
            raise RuntimeError(f"Dossier de la base introuvable : {dossier}")
        temoin = dossier / ".verifier_site"
        try:
            temoin.write_text("ok", encoding="utf-8")
            temoin.unlink()
        except OSError as exc:
            raise RuntimeError(f"Dossier de la base non accessible en écriture : {dossier} ({exc})") from exc
        if not os.access(dossier, os.W_OK):
            raise RuntimeError(f"Dossier de la base non accessible en écriture : {dossier}")

    def _suggestion_annulee(self) -> None:
        with transaction.atomic():
            suggestion = SuggestionPraticien.objects.create(
                nom=NOM_TEST,
                type="Psychologue",
                ville="Test",
                departement="00",
                source="verification",
            )
            relue = SuggestionPraticien.objects.filter(pk=suggestion.pk, nom=NOM_TEST).first()
            if relue is None:
                raise RuntimeError("La suggestion de test n'a pas pu être relue.")
            transaction.set_rollback(True)
        if SuggestionPraticien.objects.filter(nom=NOM_TEST).exists():
            raise RuntimeError("La suggestion de test n'a pas été annulée.")
