"""Met à jour les dernières parutions depuis data.bnf.fr. N'affiche que le nombre retenu."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from annuaire.bnf import telecharger_nouveautes
from annuaire.fts import rebuild_fts
from annuaire.models import Livre


class Command(BaseCommand):
    help = "Récupère les dernières parutions BnF et les met à jour par lien, sans supprimer."

    def handle(self, *args, **options):
        try:
            docs = telecharger_nouveautes()
        except RuntimeError as exc:
            raise CommandError(str(exc)) from exc
        if not docs:
            self.stdout.write("nouveautes: 0")
            return
        with transaction.atomic():
            for doc in docs:
                lien = doc["lien"] or None
                existant = Livre.objects.filter(type="nouveaute", lien=lien).first() if lien else None
                if existant:
                    existant.titre = doc["titre"]
                    existant.annee = doc["annee"]
                    existant.save(update_fields=["titre", "annee"])
                    continue
                Livre.objects.create(
                    titre=doc["titre"],
                    auteur="",
                    annee=doc["annee"],
                    lien=lien,
                    type="nouveaute",
                    statut=Livre.Statut.PUBLIE,
                )
        rebuild_fts()
        self.stdout.write(f"nouveautes: {len(docs)}")
