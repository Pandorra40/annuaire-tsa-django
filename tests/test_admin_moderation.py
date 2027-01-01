from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.test import Client, TestCase

from annuaire.models import (
    Association,
    Livre,
    Praticien,
    Signalement,
    SiteSetting,
    SuggestionAssociation,
    SuggestionLivre,
    SuggestionPraticien,
)


class AdminModerationTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        User = get_user_model()
        self.user = User.objects.create_superuser("adminmodo", "modo@example.org", "MotDePasseLong1!")
        self.client.login(username="adminmodo", password="MotDePasseLong1!")

    def _suggestion(self, **extra):
        data = dict(
            nom="Camille Demo",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            telephone="04 00 00 00 02",
            adeli="10000000002",
            statut=SuggestionPraticien.Statut.EN_ATTENTE,
        )
        data.update(extra)
        return SuggestionPraticien.objects.create(**data)

    def test_tableau_de_bord_et_maintenance(self):
        r = self.client.get(f"/{settings.ADMIN_PATH}/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Praticiens publiés")
        self.assertContains(r, "En attente")
        self.assertContains(r, "En pause")
        self.assertContains(r, "Signalements")
        self.assertContains(r, "Alertes")
        self.assertContains(r, "Refusées")
        self.assertContains(r, "Mode maintenance")
        self.assertContains(r, "Utilisateurs")
        self.assertContains(r, "Groupes")
        self.assertNotContains(r, "Suggestions de praticiens")

        enregistre = self.client.post(
            f"/{settings.ADMIN_PATH}/maintenance/",
            {"actif": "1", "message": "Pause courte."},
        )
        self.assertEqual(enregistre.status_code, 302)
        self.assertEqual(SiteSetting.get("maintenance_actif"), "1")
        self.assertEqual(SiteSetting.get("maintenance_message"), "Pause courte.")

    def test_publier_suggestion_praticien(self):
        suggestion = self._suggestion()
        r = self.client.post(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/moderer/publier-suggestion/"
        )
        self.assertEqual(r.status_code, 302)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.VALIDE)
        self.assertTrue(Praticien.objects.filter(nom="Camille Demo", statut=Praticien.Statut.PUBLIE).exists())

    def test_refuser_exige_un_motif_puis_remet_en_attente(self):
        suggestion = self._suggestion()
        refus = self.client.post(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/refuser/",
            {"motif": ""},
        )
        self.assertEqual(refus.status_code, 200)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.EN_ATTENTE)

        ok = self.client.post(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/refuser/",
            {"motif": "Identifiant introuvable."},
        )
        self.assertEqual(ok.status_code, 302)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.REFUSE)
        self.assertEqual(suggestion.motif_refus, "Identifiant introuvable.")

        retour = self.client.post(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienrefusee/{suggestion.id}/moderer/attente/"
        )
        self.assertEqual(retour.status_code, 302)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.EN_ATTENTE)

    def test_pause_puis_publication_praticien(self):
        praticien = Praticien.objects.create(
            nom="Camille Demo",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            telephone="04 00 00 00 02",
            adeli="10000000002",
            statut=Praticien.Statut.PUBLIE,
        )
        pause = self.client.post(f"/{settings.ADMIN_PATH}/annuaire/praticienpublie/{praticien.id}/moderer/pause/")
        self.assertEqual(pause.status_code, 302)
        praticien.refresh_from_db()
        self.assertEqual(praticien.statut, Praticien.Statut.MASQUEE)

        publie = self.client.post(f"/{settings.ADMIN_PATH}/annuaire/praticienenpause/{praticien.id}/moderer/publier/")
        self.assertEqual(publie.status_code, 302)
        praticien.refresh_from_db()
        self.assertEqual(praticien.statut, Praticien.Statut.PUBLIE)

    def test_association_et_livre(self):
        asso = SuggestionAssociation.objects.create(
            nom="Asso demo",
            ville="Lyon",
            departement="69",
            statut=SuggestionAssociation.Statut.EN_ATTENTE,
        )
        self.client.post(f"/{settings.ADMIN_PATH}/annuaire/suggestionassociationenattente/{asso.id}/moderer/publier-suggestion/")
        asso.refresh_from_db()
        self.assertEqual(asso.statut, SuggestionAssociation.Statut.VALIDE)
        publiee = Association.objects.get(nom="Asso demo")
        self.client.post(f"/{settings.ADMIN_PATH}/annuaire/associationpubliee/{publiee.id}/moderer/pause/")
        publiee.refresh_from_db()
        self.assertEqual(publiee.statut, Association.Statut.MASQUEE)

        livre = SuggestionLivre.objects.create(
            titre="Livre demo",
            auteur="Auteur",
            statut=SuggestionLivre.Statut.EN_ATTENTE,
        )
        self.client.post(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionlivreenattente/{livre.id}/refuser/",
            {"motif": "Hors sujet."},
        )
        livre.refresh_from_db()
        self.assertEqual(livre.statut, SuggestionLivre.Statut.REFUSE)
        self.assertEqual(livre.motif_refus, "Hors sujet.")

        publie = Livre.objects.create(titre="Guide", auteur="Auteur", statut=Livre.Statut.PUBLIE)
        self.client.post(f"/{settings.ADMIN_PATH}/annuaire/livrepublie/{publie.id}/moderer/pause/")
        publie.refresh_from_db()
        self.assertEqual(publie.statut, Livre.Statut.MASQUE)

    def test_signalement_traite_puis_rouvert(self):
        signalement = Signalement.objects.create(motif="Information inexacte", statut=Signalement.Statut.OUVERT)
        self.client.post(f"/{settings.ADMIN_PATH}/annuaire/signalementatraiter/{signalement.id}/moderer/traiter/")
        signalement.refresh_from_db()
        self.assertEqual(signalement.statut, Signalement.Statut.RESOLU)
        self.client.post(f"/{settings.ADMIN_PATH}/annuaire/signalementtraite/{signalement.id}/moderer/rouvrir/")
        signalement.refresh_from_db()
        self.assertEqual(signalement.statut, Signalement.Statut.OUVERT)

    def test_listes_filtrees(self):
        Praticien.objects.create(
            nom="Publie Demo",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            statut=Praticien.Statut.PUBLIE,
        )
        Praticien.objects.create(
            nom="Pause Demo",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            statut=Praticien.Statut.MASQUEE,
        )
        publies = self.client.get(f"/{settings.ADMIN_PATH}/annuaire/praticienpublie/")
        pause = self.client.get(f"/{settings.ADMIN_PATH}/annuaire/praticienenpause/")
        self.assertContains(publies, "Publie Demo")
        self.assertNotContains(publies, "Pause Demo")
        self.assertContains(pause, "Pause Demo")
        self.assertNotContains(pause, "Publie Demo")
        self.assertContains(publies, "Mettre en pause")
        publie = Praticien.objects.get(nom="Publie Demo")
        fiche = self.client.get(f"/{settings.ADMIN_PATH}/annuaire/praticienpublie/{publie.id}/change/")
        self.assertEqual(fiche.status_code, 200)
        self.assertContains(fiche, "Mettre en pause")

    def test_get_ne_change_pas_le_statut(self):
        suggestion = self._suggestion()
        r = self.client.get(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/moderer/publier-suggestion/"
        )
        self.assertEqual(r.status_code, 405)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.EN_ATTENTE)

    def test_post_sans_csrf_refuse(self):
        suggestion = self._suggestion()
        client = Client(enforce_csrf_checks=True)
        client.login(username="adminmodo", password="MotDePasseLong1!")
        r = client.post(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/moderer/publier-suggestion/"
        )
        self.assertEqual(r.status_code, 403)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.EN_ATTENTE)

    def test_visiteur_non_connecte_ne_peut_rien_faire(self):
        suggestion = self._suggestion()
        self.client.logout()
        pages = [
            self.client.get(f"/{settings.ADMIN_PATH}/"),
            self.client.get(f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/"),
            self.client.get(
                f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/refuser/"
            ),
            self.client.post(
                f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/moderer/publier-suggestion/"
            ),
            self.client.post(
                f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/refuser/",
                {"motif": "Non."},
            ),
            self.client.post(f"/{settings.ADMIN_PATH}/maintenance/", {"actif": "1", "message": "Fermé."}),
        ]
        for reponse in pages:
            self.assertEqual(reponse.status_code, 302)
            self.assertIn(f"/{settings.ADMIN_PATH}/login/", reponse.url)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.EN_ATTENTE)
        self.assertNotEqual(SiteSetting.get("maintenance_actif"), "1")

    def test_utilisateur_sans_droits_ne_peut_pas_publier(self):
        User = get_user_model()
        User.objects.create_user("staffvide", "vide@example.org", "MotDePasseLong1!", is_staff=True)
        suggestion = self._suggestion()
        self.client.logout()
        self.client.login(username="staffvide", password="MotDePasseLong1!")
        r = self.client.post(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/moderer/publier-suggestion/"
        )
        self.assertEqual(r.status_code, 403)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.EN_ATTENTE)
        self.assertFalse(Praticien.objects.filter(nom="Camille Demo").exists())

    def test_droit_de_modification_sans_permission_de_publication(self):
        User = get_user_model()
        staff = User.objects.create_user("staffchange", "change@example.org", "MotDePasseLong1!", is_staff=True)
        staff.user_permissions.add(
            Permission.objects.get(codename="change_suggestionpraticienenattente"),
            Permission.objects.get(codename="view_suggestionpraticienenattente"),
        )
        suggestion = self._suggestion()
        self.client.logout()
        self.client.login(username="staffchange", password="MotDePasseLong1!")
        r = self.client.post(
            f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienenattente/{suggestion.id}/moderer/publier-suggestion/"
        )
        self.assertEqual(r.status_code, 403)
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.statut, SuggestionPraticien.Statut.EN_ATTENTE)

    def test_motif_de_refus_echappe(self):
        suggestion = self._suggestion(statut=SuggestionPraticien.Statut.REFUSE, motif_refus="<script>alert(1)</script>")
        r = self.client.get(f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienrefusee/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(r, "<script>alert(1)</script>")
        fiche = self.client.get(f"/{settings.ADMIN_PATH}/annuaire/suggestionpraticienrefusee/{suggestion.id}/change/")
        self.assertEqual(fiche.status_code, 200)
        self.assertContains(fiche, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(fiche, "<script>alert(1)</script>")

    def test_maintenance_reservee_au_superutilisateur_et_admin_accessible(self):
        User = get_user_model()
        User.objects.create_user("staffmaint", "maint@example.org", "MotDePasseLong1!", is_staff=True)
        self.client.logout()
        self.client.login(username="staffmaint", password="MotDePasseLong1!")
        refuse = self.client.post(f"/{settings.ADMIN_PATH}/maintenance/", {"actif": "1", "message": "Fermé."})
        self.assertEqual(refuse.status_code, 403)
        self.assertNotEqual(SiteSetting.get("maintenance_actif"), "1")

        self.client.logout()
        self.client.login(username="adminmodo", password="MotDePasseLong1!")
        get_interdit = self.client.get(f"/{settings.ADMIN_PATH}/maintenance/")
        self.assertEqual(get_interdit.status_code, 405)
        SiteSetting.set("maintenance_actif", "1")
        SiteSetting.set("maintenance_message", "Pause courte.")
        admin = self.client.get(f"/{settings.ADMIN_PATH}/")
        self.assertEqual(admin.status_code, 200)
        self.assertContains(admin, "Mode maintenance")
        visiteur = Client()
        public = visiteur.get("/")
        self.assertEqual(public.status_code, 302)
        self.assertEqual(public.url, "/maintenance")
