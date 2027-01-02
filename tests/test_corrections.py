import sqlite3
import tempfile
import urllib.error
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.conf import settings as reglages
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from annuaire.anti_spam import jeton_formulaire
from annuaire.constantes import MOTIF_RETRAIT
from annuaire.models import Livre, Praticien, Signalement, SuggestionPraticien


def _praticien():
    return Praticien.objects.create(
        nom="Camille Demo",
        type="Psychologue",
        ville="Lyon",
        departement="69",
        telephone="04 00 00 00 01",
        statut=Praticien.Statut.PUBLIE,
    )


class ImportRefuseTests(TestCase):
    def test_sqlite_table_manquante_ne_vide_pas(self):
        Praticien.objects.create(
            nom="Deja la",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            statut=Praticien.Statut.PUBLIE,
        )
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.sqlite3"
            src = sqlite3.connect(source)
            src.execute("CREATE TABLE praticiens (id INTEGER, nom TEXT)")
            src.commit()
            src.close()
            with self.assertRaises(CommandError) as erreur:
                call_command("importer_sqlite", source=str(source), vider=True, stdout=StringIO())
        self.assertIn("Tables manquantes", str(erreur.exception))
        self.assertTrue(Praticien.objects.filter(nom="Deja la").exists())

    def test_mysql_table_manquante_ne_vide_pas(self):
        Praticien.objects.create(
            nom="Deja la",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            statut=Praticien.Statut.PUBLIE,
        )
        with tempfile.TemporaryDirectory() as tmp:
            chemin = Path(tmp) / "dump.sql"
            chemin.write_text(
                "INSERT INTO `praticiens` (`id`, `nom`) VALUES (1, 'Nouveau');\n",
                encoding="utf-8",
            )
            with self.assertRaises(CommandError) as erreur:
                call_command("importer_mysql", dump=str(chemin), vider=True, stdout=StringIO())
        self.assertIn("Tables manquantes", str(erreur.exception))
        self.assertTrue(Praticien.objects.filter(nom="Deja la").exists())


class SignalerEtLimitesTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        self.praticien = _praticien()

    def test_identifiant_invalide_404(self):
        for valeur in ("abc", "0", "-2", "1.5"):
            with self.subTest(valeur=valeur):
                self.assertEqual(self.client.get(f"/signaler?id={valeur}").status_code, 404)

    def test_envois_invalides_ne_comptent_pas_dans_le_plafond_global(self):
        for _ in range(8):
            self.client.post("/suggerer", {"nom": ""})
        self.assertIsNone(cache.get("rl:suggestion:global"))
        self.assertIsNone(cache.get("rl:suggestion_tentative:global"))

    def test_retrait_jamais_bloque(self):
        cache.set("rl:signalement:127.0.0.1", 5, 3600)
        cache.set("rl:signalement:global", 100, 3600)
        r = self.client.post(
            "/signaler",
            {
                "id": str(self.praticien.id),
                "motif": MOTIF_RETRAIT,
                "detail": "",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Signalement.objects.count(), 1)


class BnfEtAdminTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        user = get_user_model().objects.create_superuser("admincorr", "corr@example.org", "MotDePasseLong1!")
        self.client.login(username="admincorr", password="MotDePasseLong1!")
        self.user = user

    def test_nouveaute_mise_a_jour_sans_suppression_ni_republication(self):
        ancien = Livre.objects.create(
            titre="Ancien titre",
            auteur="",
            lien="https://catalogue.bnf.fr/ark:/12148/garde",
            type="nouveaute",
            statut=Livre.Statut.MASQUE,
        )
        autre = Livre.objects.create(
            titre="Reste",
            auteur="",
            lien="https://catalogue.bnf.fr/ark:/12148/reste",
            type="nouveaute",
            statut=Livre.Statut.PUBLIE,
        )
        docs = [{"titre": "Titre relu", "annee": 2026, "lien": "https://catalogue.bnf.fr/ark:/12148/garde"}]
        with patch(
            "annuaire.management.commands.actualiser_nouveautes_bnf.telecharger_nouveautes",
            return_value=docs,
        ):
            call_command("actualiser_nouveautes_bnf", stdout=StringIO())
        ancien.refresh_from_db()
        self.assertEqual(ancien.titre, "Titre relu")
        self.assertEqual(ancien.statut, Livre.Statut.MASQUE)
        self.assertTrue(Livre.objects.filter(pk=autre.pk).exists())

    def test_annuler_utilise_le_retour(self):
        suggestion = SuggestionPraticien.objects.create(
            nom="Camille Demo",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            statut=SuggestionPraticien.Statut.EN_ATTENTE,
        )
        retour = f"/{reglages.ADMIN_PATH}/annuaire/suggestionpraticienenattente/"
        r = self.client.get(
            f"/{reglages.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/refuser/",
            {"next": retour},
        )
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, f'href="{retour}"')
        self.assertNotContains(r, 'href=".."')

    def test_publication_journalisee_et_reservee_a_l_attente(self):
        suggestion = SuggestionPraticien.objects.create(
            nom="Camille Demo",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            telephone="04 00 00 00 02",
            adeli="10000000002",
            statut=SuggestionPraticien.Statut.EN_ATTENTE,
        )
        r = self.client.post(
            f"/{reglages.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/moderer/publier-suggestion/"
        )
        self.assertEqual(r.status_code, 302)
        self.assertTrue(LogEntry.objects.filter(object_id=str(suggestion.id), change_message__contains="publier-suggestion").exists())

        deja = SuggestionPraticien.objects.create(
            nom="Deja validee",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            telephone="04 00 00 00 03",
            adeli="10000000003",
            statut=SuggestionPraticien.Statut.VALIDE,
        )
        avant = Praticien.objects.count()
        self.client.post(
            f"/{reglages.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{deja.id}/moderer/publier-suggestion/"
        )
        deja.refresh_from_db()
        self.assertEqual(deja.statut, SuggestionPraticien.Statut.VALIDE)
        self.assertEqual(Praticien.objects.count(), avant)

    def test_boutons_sans_requete_stockee(self):
        from annuaire.admin import PraticienPublieAdmin, site

        _praticien()
        admin = PraticienPublieAdmin(Praticien, site)
        self.assertFalse(hasattr(admin, "_request"))
        from annuaire.admin import _requete_admin

        self.assertIsNone(_requete_admin.get())
        page = self.client.get(f"/{reglages.ADMIN_PATH}/annuaire/praticienpublie/")
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Mettre en pause")
        self.assertIsNone(_requete_admin.get())


class JournalEtReglagesTests(TestCase):
    def test_timeout_email(self):
        from django.conf import settings

        self.assertEqual(settings.EMAIL_TIMEOUT, 10)

    @override_settings(PUSHBULLET_TOKEN="jeton-test")
    def test_echec_pushbullet_journalise(self):
        from annuaire.pushbullet import notifier

        with patch("annuaire.pushbullet.urllib.request.urlopen", side_effect=urllib.error.URLError("hors ligne")):
            with self.assertLogs("annuaire", level="WARNING") as journal:
                notifier("Titre", "Corps")
        self.assertTrue(any("Pushbullet" in ligne for ligne in journal.output))

    def test_echec_email_journalise(self):
        from annuaire.mail import envoyer_message_praticien

        with patch("annuaire.mail.EmailMessage.send", side_effect=OSError("smtp")):
            with self.assertLogs("annuaire", level="ERROR") as journal:
                with self.assertRaises(OSError):
                    envoyer_message_praticien(
                        destinataire="praticien@example.org",
                        nom="Parent",
                        email_visiteur="parent@example.org",
                        message="Bonjour",
                        praticien_id=1,
                        token="a" * 32,
                        praticien_nom="Camille Demo",
                    )
        self.assertTrue(any("contact" in ligne for ligne in journal.output))
        self.assertFalse(any("praticien@example.org" in ligne for ligne in journal.output))

    def test_css_gitignore_et_compose(self):
        racine = Path(__file__).resolve().parent.parent
        self.assertFalse((racine / "annuaire/static/annuaire/site.css").exists())
        css = (racine / "annuaire/static/css/site.css").read_text(encoding="utf-8")
        self.assertIn("html.lecture h1", css)
        ignore = (racine / ".gitignore").read_text(encoding="utf-8")
        for motif in (".impeccable/", "*.sqlite*", "*.db", "*.sql", ".env.*"):
            self.assertIn(motif, ignore)
        compose = (racine / "docker-compose.portainer.yml").read_text(encoding="utf-8")
        self.assertIn("DJANGO_ADMIN_2FA:-0", compose)
        self.assertIn("nouveautes_bnf.sh", compose)
        self.assertIn("annuaire-tsa-django-nouveautes", compose)

    def test_boucle_bnf_journalise_sans_s_arreter(self):
        import os
        import stat
        import subprocess
        import tempfile

        racine = Path(__file__).resolve().parent.parent
        script = racine / "docker" / "nouveautes_bnf.sh"
        with tempfile.TemporaryDirectory() as tmp:
            faux = Path(tmp)
            python = faux / "python"
            python.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            sleep = faux / "sleep"
            sleep.write_text("#!/bin/sh\nprintf 'attente %s\\n' $1\n/bin/sleep 2\n", encoding="utf-8")
            python.chmod(python.stat().st_mode | stat.S_IEXEC)
            sleep.chmod(sleep.stat().st_mode | stat.S_IEXEC)
            env = os.environ.copy()
            env["PATH"] = f"{tmp}:{env.get('PATH', '')}"
            proc = subprocess.Popen(
                ["sh", str(script)],
                cwd=racine,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                sortie, erreurs = proc.communicate(timeout=1)
            except subprocess.TimeoutExpired:
                proc.kill()
                sortie, erreurs = proc.communicate()
            else:
                self.fail("La boucle BnF s'est arrêtée après un échec.")
        self.assertIn("Échec de actualiser_nouveautes_bnf", erreurs)
        self.assertIn("attente 3600", sortie)


class EmailEtNouveautesTests(TestCase):
    def test_email_valide(self):
        from annuaire.texte import email_valide

        self.assertTrue(email_valide("parent@example.org"))
        self.assertTrue(email_valide("parent@sous.example.org"))
        self.assertFalse(email_valide("parent@example"))
        self.assertFalse(email_valide("a@" + "a." * 200 + "org"))

    def test_nouveautes_les_plus_recentes_d_abord(self):
        for i in range(9):
            Livre.objects.create(titre=f"Ancien {i}", auteur="", annee=2024, type="nouveaute")
        recent = Livre.objects.create(titre="Récent", auteur="", annee=2026, type="nouveaute")
        nouveautes = self.client.get("/ressources/livres").context["nouveautes"]
        self.assertEqual(len(nouveautes), 9)
        self.assertEqual(nouveautes[0], recent)
