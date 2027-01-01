from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings

from annuaire.management.commands.verifier_site import NOM_TEST
from annuaire.models import SiteSetting, SuggestionPraticien


class SanteTests(TestCase):
    def test_sante_ok_sans_donnee(self):
        r = self.client.get("/sante/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content, b"")

    def test_sante_indisponible(self):
        with patch("annuaire.sante.base_lisible", return_value=False):
            r = self.client.get("/sante/")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.content, b"")

    def test_sante_pendant_maintenance(self):
        SiteSetting.set("maintenance_actif", "1")
        r = self.client.get("/sante/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content, b"")
        accueil = self.client.get("/")
        self.assertEqual(accueil.status_code, 302)


class VerifierSiteTests(TestCase):
    def test_verifier_site_ok_et_sans_trace(self):
        sortie = StringIO()
        avant = SuggestionPraticien.objects.count()
        call_command("verifier_site", stdout=sortie)
        self.assertEqual(sortie.getvalue().strip(), "OK")
        self.assertEqual(SuggestionPraticien.objects.count(), avant)
        self.assertFalse(SuggestionPraticien.objects.filter(nom=NOM_TEST).exists())

    @override_settings(PUSHBULLET_TOKEN="jeton-test")
    @patch("annuaire.pushbullet.urllib.request.urlopen")
    def test_verifier_site_sans_pushbullet(self, mock_urlopen):
        call_command("verifier_site", stdout=StringIO())
        mock_urlopen.assert_not_called()

    def test_verifier_site_migrations_manquantes(self):
        plan = [(type("M", (), {"app_label": "annuaire", "name": "0006_absente"})(), False)]
        with patch("annuaire.management.commands.verifier_site.MigrationExecutor") as executeur:
            executeur.return_value.migration_plan.return_value = plan
            with self.assertRaises(SystemExit) as erreur:
                call_command("verifier_site", stdout=StringIO(), stderr=StringIO())
        self.assertEqual(erreur.exception.code, 1)

    def test_verifier_site_dossier_non_inscriptible(self):
        with patch.object(Path, "write_text", side_effect=OSError("lecture seule")):
            erreurs = StringIO()
            with self.assertRaises(SystemExit) as erreur:
                call_command("verifier_site", stdout=StringIO(), stderr=erreurs)
        self.assertEqual(erreur.exception.code, 1)
        self.assertIn("non accessible en écriture", erreurs.getvalue())
