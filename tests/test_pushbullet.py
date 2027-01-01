import json
import urllib.error
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings

from annuaire.anti_spam import jeton_formulaire
from annuaire.constantes import SEUIL_ALERTES
from annuaire.models import Praticien, PraticienContact, Signalement, SuggestionPraticien
from annuaire.pushbullet import notifier


class _Reponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _praticien():
    return Praticien.objects.create(
        nom="Camille Demo",
        type="Psychologue",
        ville="Lyon",
        departement="69",
        telephone="04 00 00 00 01",
        statut=Praticien.Statut.PUBLIE,
    )


@override_settings(PUSHBULLET_TOKEN="jeton-test")
class PushbulletTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        self.praticien = _praticien()

    def _corps(self, mock_urlopen):
        return [json.loads(appel.args[0].data.decode()) for appel in mock_urlopen.call_args_list]

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    def test_sans_jeton_aucun_envoi(self, mock_urlopen):
        with override_settings(PUSHBULLET_TOKEN=""):
            notifier("Titre", "Corps")
        mock_urlopen.assert_not_called()

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    def test_envoi_urllib(self, mock_urlopen):
        notifier("Titre", "Corps")
        requete = mock_urlopen.call_args.args[0]
        self.assertEqual(requete.full_url, "https://api.pushbullet.com/v2/pushes")
        self.assertEqual(requete.get_header("Access-token"), "jeton-test")
        self.assertEqual(json.loads(requete.data.decode()), {"type": "note", "title": "Titre", "body": "Corps"})
        self.assertEqual(mock_urlopen.call_args.kwargs["timeout"], 5)

    @patch("annuaire.pushbullet.urllib.request.urlopen", side_effect=urllib.error.URLError("hors ligne"))
    def test_echec_reseau_ignore(self, mock_urlopen):
        notifier("Titre", "Corps")
        mock_urlopen.assert_called_once()

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    def test_suggestion_praticien(self, mock_urlopen):
        r = self.client.post(
            "/suggerer",
            {
                "role": "famille",
                "nom": "Nouveau Pro",
                "type": "Psychologue",
                "ville": "Lille",
                "code_postal": "59000",
                "telephone": "03 00 00 00 00",
                "ages": ["Enfant"],
                "adeli": "12345678901",
                "consentement": "on",
                "contact_auteur": "famille@example.org",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SuggestionPraticien.objects.count(), 1)
        corps = self._corps(mock_urlopen)
        self.assertEqual(len(corps), 1)
        self.assertEqual(corps[0]["title"], "Nouvelle suggestion — Annuaire TSA")
        self.assertIn("Nouveau Pro", corps[0]["body"])
        self.assertIn("réponse possible : famille@example.org", corps[0]["body"])

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    def test_honeypot_sans_notification(self, mock_urlopen):
        self.client.post(
            "/suggerer",
            {
                "role": "famille",
                "nom": "Bot",
                "type": "Psychologue",
                "ville": "Lille",
                "code_postal": "59000",
                "telephone": "03 00 00 00 00",
                "ages": ["Enfant"],
                "adeli": "12345678901",
                "consentement": "on",
                "adresse_complement": "spam",
                "jeton_temps": jeton_formulaire(),
            },
        )
        mock_urlopen.assert_not_called()

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    def test_suggestion_association_et_livre(self, mock_urlopen):
        self.client.post(
            "/associations/suggerer",
            {"nom": "Asso test", "ville": "Lyon", "departement": "69", "jeton_temps": jeton_formulaire()},
        )
        self.client.post(
            "/ressources/livres/suggerer",
            {"titre": "Titre démo", "auteur": "Auteur", "jeton_temps": jeton_formulaire()},
        )
        titres = [item["title"] for item in self._corps(mock_urlopen)]
        self.assertEqual(titres, ["Suggestion association — Annuaire TSA", "Suggestion livre — Annuaire TSA"])

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    def test_signalement_puis_alerte_au_seuil(self, mock_urlopen):
        for i in range(SEUIL_ALERTES):
            r = self.client.post(
                "/signaler",
                {
                    "id": str(self.praticien.id),
                    "motif": "Doublon",
                    "detail": f"Signalement de démonstration numéro {i + 1}.",
                    "jeton_temps": jeton_formulaire(),
                },
            )
            self.assertEqual(r.status_code, 302)
        self.assertEqual(Signalement.objects.count(), SEUIL_ALERTES)
        titres = [item["title"] for item in self._corps(mock_urlopen)]
        self.assertEqual(titres.count("Signalement — Annuaire TSA"), SEUIL_ALERTES)
        self.assertEqual(titres.count("Alerte — Annuaire TSA"), 1)
        self.assertEqual(titres[-1], "Alerte — Annuaire TSA")

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_message_de_contact(self, mock_urlopen):
        PraticienContact.objects.create(
            praticien=self.praticien, email="praticien-demo@example.org", actif=True
        )
        r = self.client.post(
            f"/praticien/{self.praticien.id}/contact",
            {
                "nom": "Parent Demo",
                "email": "parent@example.org",
                "message": "Bonjour, je souhaite un rendez-vous.",
                "consentement": "on",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        corps = self._corps(mock_urlopen)
        self.assertEqual(len(corps), 1)
        self.assertEqual(corps[0]["title"], "Message de contact — Annuaire TSA")
        self.assertEqual(corps[0]["body"], "Camille Demo a reçu un message de Parent Demo.")
        self.assertNotIn("praticien-demo@example.org", corps[0]["body"])

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    def test_desactivation_du_formulaire(self, mock_urlopen):
        contact = PraticienContact.objects.create(
            praticien=self.praticien, email="praticien-demo@example.org", actif=True
        )
        r = self.client.post("/desactivation-contact", {"desactiver": contact.token_desact})
        self.assertEqual(r.status_code, 200)
        contact.refresh_from_db()
        self.assertFalse(contact.actif)
        corps = self._corps(mock_urlopen)
        self.assertEqual(len(corps), 1)
        self.assertEqual(corps[0]["title"], "Formulaire désactivé — Annuaire TSA")
        self.assertEqual(corps[0]["body"], "Un praticien a coupé son formulaire de contact via le lien.")
        self.client.post("/desactivation-contact", {"desactiver": contact.token_desact})
        self.assertEqual(mock_urlopen.call_count, 1)

    @patch("annuaire.pushbullet.urllib.request.urlopen", return_value=_Reponse())
    def test_echecs_de_connexion_admin(self, mock_urlopen):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_superuser("adminpush", "push@example.org", "MotDePasseLong1!")
        for _ in range(4):
            self.client.post(
                f"/{settings.ADMIN_PATH}/login/",
                {"username": "adminpush", "password": "faux"},
                REMOTE_ADDR="127.0.0.1",
            )
        mock_urlopen.assert_not_called()
        self.client.post(
            f"/{settings.ADMIN_PATH}/login/",
            {"username": "adminpush", "password": "faux"},
            REMOTE_ADDR="127.0.0.1",
        )
        corps = self._corps(mock_urlopen)
        self.assertEqual(len(corps), 1)
        self.assertEqual(corps[0]["title"], "Alertes login admin — Annuaire TSA")
        self.assertEqual(corps[0]["body"], "5 échecs de connexion en 15 min depuis 127.0.0.1")
        ok = self.client.post(
            f"/{settings.ADMIN_PATH}/login/",
            {"username": "adminpush", "password": "MotDePasseLong1!"},
            REMOTE_ADDR="127.0.0.1",
        )
        self.assertEqual(ok.status_code, 302)
        self.assertEqual(mock_urlopen.call_count, 1)
