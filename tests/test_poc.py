from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from annuaire.anti_spam import jeton_formulaire
from annuaire.fts import rebuild_fts
from annuaire.models import AdminTOTP
from annuaire.totp import code_totp
from annuaire.models import (
    Association,
    Livre,
    Praticien,
    PraticienContact,
    Signalement,
    SiteSetting,
    SuggestionPraticien,
    Video,
)


def _suggestion(**extra):
    data = {
        "role": "famille",
        "nom": "Nouveau Pro",
        "type": "Psychologue",
        "ville": "Lille",
        "code_postal": "59000",
        "telephone": "03 00 00 00 00",
        "ages": ["Enfant"],
        "adeli": "12345678901",
        "consentement": "on",
        "jeton_temps": jeton_formulaire(),
    }
    data.update(extra)
    return data


def _praticien(**kwargs):
    data = dict(
        nom="Camille Exemple",
        type="Psychologue",
        ville="Lyon",
        departement="69",
        telephone="04 00 00 00 01",
        ages="Enfant,Adolescent",
        adeli="10000000001",
        statut=Praticien.Statut.PUBLIE,
        fait_bilans=1,
        teleconsultation=True,
    )
    data.update(kwargs)
    return Praticien.objects.create(**data)


class PagesPubliquesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("createcachetable")
        cls.p = _praticien()
        _praticien(nom="Alex Fictif", type="Orthophoniste", ville="Beziers", departement="34", adeli="10000000002", telephone="", site_web="https://example.org/alex")
        Association.objects.create(
            nom="Association Démo",
            ville="Lyon",
            departement="69",
            description="Association fictive de démonstration pour les familles concernées par les troubles du spectre autistique dans la région lyonnaise et au-delà.",
        )
        Livre.objects.create(titre="Guide démo", auteur="Auteur Fictif", categorie="guide pratique")
        Video.objects.create(type="chaine", titre="Chaîne démo", chaine="Démo", url="https://www.youtube.com/@demo/videos", pourquoi="Exemple")
        rebuild_fts()

    def test_accueil(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Camille Exemple")
        self.assertContains(r, "Annuaire TSA")

    def test_fiche_praticien(self):
        r = self.client.get(f"/praticien/{self.p.id}")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Camille Exemple")
        self.assertNotContains(r, "praticien-demo@")

    def test_departement_et_ville(self):
        self.assertEqual(self.client.get("/departement/69").status_code, 200)
        self.assertContains(self.client.get("/departement/69"), "Camille Exemple")
        r = self.client.get("/ville/lyon")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Camille Exemple")

    def test_associations_cra_ressources_legales(self):
        for url in [
            "/associations",
            "/cra",
            "/ressources/livres",
            "/ressources/videos",
            "/apropos",
            "/contact",
            "/mentions",
            "/donnees-praticiens",
            "/remerciements",
            "/suggerer",
            "/associations/suggerer",
            "/ressources/livres/suggerer",
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_redirections(self):
        self.assertEqual(self.client.get("/ressources").status_code, 301)
        self.assertEqual(self.client.get("/couts").status_code, 301)
        self.assertEqual(self.client.get("/recherche").status_code, 301)
        self.assertEqual(self.client.get("/stats").status_code, 404)
        r = self.client.get("/suggerer/")
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r.url, "/suggerer")

    def test_robots_sitemap(self):
        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertNotContains(robots, settings.ADMIN_PATH)
        self.assertContains(robots, "Disallow: /signaler")
        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertContains(sitemap, f"/praticien/{self.p.id}")

    def test_fiche_masquee_introuvable(self):
        cachee = _praticien(nom="Masquée", statut=Praticien.Statut.MASQUEE, adeli="10000000003")
        self.assertEqual(self.client.get(f"/praticien/{cachee.id}").status_code, 404)


class RechercheTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("createcachetable")
        _praticien()
        _praticien(nom="Alex Fictif", type="Orthophoniste", ville="Béziers", departement="34", adeli="10000000002", site_web="https://example.org/alex")
        rebuild_fts()

    def test_recherche_ville_sans_accent(self):
        r = self.client.get("/", {"q": "beziers"})
        self.assertContains(r, "Alex Fictif")
        self.assertNotContains(r, "Camille Exemple")

    def test_recherche_et_metier_ville(self):
        r = self.client.get("/", {"q": "orthophoniste beziers"})
        self.assertContains(r, "Alex Fictif")
        r2 = self.client.get("/", {"q": "orthophoniste lyon"})
        self.assertNotContains(r2, "Alex Fictif")
        self.assertNotContains(r2, "Camille Exemple")

    def test_filtre_bilan_inconnu_exclu_du_oui(self):
        _praticien(nom="Sans info bilans", ville="Nantes", departement="44", adeli="10000000004", fait_bilans=None, telephone="02 00 00 00 00")
        rebuild_fts()
        r = self.client.get("/", {"bilans": "oui"})
        self.assertContains(r, "Camille Exemple")
        self.assertNotContains(r, "Sans info bilans")


class FormulairesTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        self.p = _praticien()
        rebuild_fts()

    def test_page_suggerer_reprend_le_formulaire_nuxt(self):
        r = self.client.get("/suggerer")
        self.assertContains(r, "Qui remplit ?")
        self.assertContains(r, "Code postal")
        self.assertContains(r, "visibles publiquement")
        self.assertNotContains(r, "Département *")

    def test_suggestion_praticien_ok(self):
        r = self.client.post("/suggerer", _suggestion())
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SuggestionPraticien.objects.count(), 1)
        suggestion = SuggestionPraticien.objects.get()
        self.assertEqual(suggestion.departement, "59")

    def test_suggestion_famille_range_le_texte_dans_autres_infos(self):
        r = self.client.post(
            "/suggerer",
            _suggestion(ce_que_je_sais="Reçoit surtout des enfants.", tarifs="80 euros"),
        )
        self.assertEqual(r.status_code, 302)
        suggestion = SuggestionPraticien.objects.get()
        self.assertEqual(suggestion.autres_infos, "Reçoit surtout des enfants.")
        self.assertFalse(suggestion.tarifs)

    def test_suggestion_sans_rpps_refusee(self):
        r = self.client.post("/suggerer", _suggestion(adeli="", nom="Sans Id"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(SuggestionPraticien.objects.count(), 0)
        self.assertContains(r, "RPPS")

    def test_honeypot_ne_cree_rien(self):
        r = self.client.post("/suggerer", _suggestion(nom="Bot", adresse_complement="spam"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SuggestionPraticien.objects.count(), 0)

    def test_signalement(self):
        r = self.client.post(
            f"/signaler?id={self.p.id}",
            {
                "id": str(self.p.id),
                "motif": "Doublon",
                "detail": "Cette fiche semble en double avec une autre.",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Signalement.objects.count(), 1)

    def test_fiche_propose_correction_et_retrait(self):
        r = self.client.get(f"/praticien/{self.p.id}")
        self.assertContains(r, "Corriger mes informations")
        self.assertContains(r, "Retirer ma fiche")
        self.assertContains(r, "motif=correction")
        self.assertContains(r, "motif=retrait")

    def test_retrait_sans_justification(self):
        from annuaire.constantes import MOTIF_RETRAIT

        page = self.client.get(f"/signaler?id={self.p.id}&motif=retrait")
        self.assertContains(page, "sans que vous ayez à vous justifier")
        r = self.client.post(
            "/signaler",
            {
                "id": str(self.p.id),
                "motif": MOTIF_RETRAIT,
                "detail": "",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertIn("retrait=1", r.url)
        self.assertEqual(Signalement.objects.get().motif, MOTIF_RETRAIT)
        suivi = self.client.get(r.url)
        self.assertContains(suivi, "Demande de retrait enregistrée")

    def test_correction_exige_la_nouvelle_valeur(self):
        from annuaire.constantes import MOTIF_CORRECTION

        refuse = self.client.post(
            "/signaler",
            {
                "id": str(self.p.id),
                "motif": MOTIF_CORRECTION,
                "rubrique": "telephone",
                "corr_telephone": "",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(refuse.status_code, 200)
        self.assertEqual(Signalement.objects.count(), 0)
        accepte = self.client.post(
            "/signaler",
            {
                "id": str(self.p.id),
                "motif": MOTIF_CORRECTION,
                "rubrique": "telephone",
                "corr_telephone": "04 00 00 00 99",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(accepte.status_code, 302)
        detail = Signalement.objects.get().detail or ""
        self.assertIn("corrigé", detail)
        self.assertIn("Téléphone", detail)

    def test_suggerer_mode_praticien_et_compteur(self):
        r = self.client.get("/suggerer")
        self.assertContains(r, "Suggérer votre fiche")
        self.assertContains(r, "Où consultez-vous ?")
        self.assertContains(r, "Retirer")
        self.assertContains(r, "0 / 800")
        self.assertContains(r, "annuaire.sante.fr")

    def test_cra_regions_et_libelle(self):
        r = self.client.get("/cra")
        self.assertContains(r, "Spécialisés")
        self.assertNotContains(r, "Ressources nationales")
        html = r.content.decode()
        self.assertLess(html.find("France entière"), html.find("Outre-mer"))

    def test_apropos_et_donnees_textes(self):
        apropos = self.client.get("/apropos")
        self.assertContains(apropos, "290 associations")
        self.assertContains(apropos, "vibecodé")
        self.assertContains(apropos, "Puis-je réutiliser ou adapter ce projet ?")
        donnees = self.client.get("/donnees-praticiens")
        self.assertContains(donnees, "Qui y a accès")
        self.assertContains(donnees, "Mailmeteor")

    def test_suggestion_livre(self):
        r = self.client.post(
            "/ressources/livres/suggerer",
            {"titre": "Titre démo", "auteur": "Auteur", "jeton_temps": jeton_formulaire()},
        )
        self.assertEqual(r.status_code, 302)

    def test_suggestion_association(self):
        r = self.client.post(
            "/associations/suggerer",
            {"nom": "Asso test", "ville": "Lyon", "departement": "69", "jeton_temps": jeton_formulaire()},
        )
        self.assertEqual(r.status_code, 302)


class ContactEmailTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        self.p = _praticien()
        self.contact = PraticienContact.objects.create(
            praticien=self.p, email="praticien-demo@example.org", actif=True
        )

    def test_email_jamais_affiche(self):
        r = self.client.get(f"/praticien/{self.p.id}")
        self.assertContains(r, "Écrire à ce praticien")
        self.assertContains(r, "Pas besoin d’appeler")
        self.assertContains(r, 'class="contact-praticien')
        self.assertNotContains(r, "praticien-demo@example.org")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_envoi_contact(self):
        from django.core import mail
        import time

        r = self.client.post(
            f"/praticien/{self.p.id}/contact",
            {
                "nom": "Parent Demo",
                "email": "parent@example.org",
                "message": "Bonjour, je souhaite un rendez-vous.",
                "consentement": "on",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["praticien-demo@example.org"])
        self.assertNotIn("praticien-demo@example.org", r.url)

    def test_desactivation_get_ne_coupe_pas(self):
        token = self.contact.token_desact
        r = self.client.get(f"/api/contact?desactiver={token}")
        self.assertEqual(r.status_code, 200)
        self.contact.refresh_from_db()
        self.assertTrue(self.contact.actif)
        r2 = self.client.post("/api/contact", {"desactiver": token})
        self.assertEqual(r2.status_code, 200)
        self.contact.refresh_from_db()
        self.assertFalse(self.contact.actif)


class AdminAccesTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        User = get_user_model()
        self.user = User.objects.create_superuser("adminpoc", "admin@example.org", "MotDePasseLong1!")

    def test_admin_chemin_non_standard(self):
        r = self.client.get("/admin")
        self.assertEqual(r.status_code, 404)
        r2 = self.client.get(f"/{settings.ADMIN_PATH}/")
        self.assertIn(r2.status_code, {200, 302})

    def test_admin_login_requis(self):
        r = self.client.get(f"/{settings.ADMIN_PATH}/")
        self.assertEqual(r.status_code, 302)
        self.assertIn(f"/{settings.ADMIN_PATH}/login/", r.url)

    def test_admin_connecte(self):
        self.client.login(username="adminpoc", password="MotDePasseLong1!")
        r = self.client.get(f"/{settings.ADMIN_PATH}/")
        self.assertEqual(r.status_code, 200)

    @override_settings(ADMIN_ALLOWED_CIDRS=["203.0.113.0/24"])
    def test_admin_refuse_hors_reseau(self):
        r = self.client.get(f"/{settings.ADMIN_PATH}/login/", REMOTE_ADDR="127.0.0.1")
        self.assertEqual(r.status_code, 403)

    @override_settings(ADMIN_ALLOWED_CIDRS=["127.0.0.0/8"])
    def test_admin_autorise_reseau(self):
        r = self.client.get(f"/{settings.ADMIN_PATH}/login/", REMOTE_ADDR="127.0.0.1")
        self.assertEqual(r.status_code, 200)

    @override_settings(
        ADMIN_ALLOWED_CIDRS=["203.0.113.0/24"],
        BEHIND_PROXY=True,
        TRUSTED_PROXY_CIDRS=["192.0.2.0/24"],
    )
    def test_admin_ignore_x_real_ip_usurpe(self):
        r = self.client.get(
            f"/{settings.ADMIN_PATH}/login/",
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_REAL_IP="203.0.113.3",
        )
        self.assertEqual(r.status_code, 403)

    @override_settings(
        ADMIN_ALLOWED_CIDRS=["198.51.100.10/32"],
        BEHIND_PROXY=True,
        TRUSTED_PROXY_CIDRS=["198.51.100.10/32"],
    )
    def test_admin_accepte_le_proxy(self):
        r = self.client.get(f"/{settings.ADMIN_PATH}/login/", REMOTE_ADDR="198.51.100.10")
        self.assertEqual(r.status_code, 200)

    def test_login_admin_limite(self):
        for _ in range(10):
            self.client.post(
                f"/{settings.ADMIN_PATH}/login/",
                {"username": "adminpoc", "password": "faux"},
                REMOTE_ADDR="127.0.0.1",
            )
        r = self.client.post(
            f"/{settings.ADMIN_PATH}/login/",
            {"username": "adminpoc", "password": "faux"},
            REMOTE_ADDR="127.0.0.1",
        )
        self.assertEqual(r.status_code, 429)

    def test_publication_suggestion_admin(self):
        s = SuggestionPraticien.objects.create(
            nom="Publiable",
            type="Psychologue",
            ville="Lyon",
            departement="69",
            telephone="04 00 00 00 09",
            ages="Adulte",
            adeli="10987654321",
        )
        s.publier()
        self.assertTrue(Praticien.objects.filter(nom="Publiable").exists())


class MaintenanceTests(TestCase):
    def setUp(self):
        call_command("createcachetable")
        SiteSetting.set("maintenance_actif", "1")
        SiteSetting.set("maintenance_message", "Pause technique.")

    def test_visiteur_redirige(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.url, "/maintenance")
        page = self.client.get("/maintenance")
        self.assertEqual(page.status_code, 503)
        self.assertContains(page, "Pause technique.", status_code=503)


class ImportSqliteTests(TestCase):
    def test_importer_sqlite_compte_seulement(self):
        import sqlite3
        import tempfile
        from io import StringIO
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.sqlite3"
            src = sqlite3.connect(source)
            from annuaire.management.commands.importer_mysql import TABLES

            for table in TABLES:
                src.execute(f'CREATE TABLE "{table}" (id INTEGER)')
            src.execute("DROP TABLE praticiens")
            src.execute(
                "CREATE TABLE praticiens (id INTEGER, nom TEXT, type TEXT, ville TEXT, departement TEXT, statut TEXT, adeli TEXT)"
            )
            src.execute(
                "INSERT INTO praticiens VALUES (9, 'Import Fictif', 'Psychologue', 'Lyon', '69', 'publie', '10000000009')"
            )
            src.commit()
            src.close()
            sortie = StringIO()
            call_command("importer_sqlite", source=str(source), vider=True, stdout=sortie)
            texte = sortie.getvalue()
            self.assertIn("praticiens: 1", texte)
            self.assertNotIn("Import Fictif", texte)
            self.assertTrue(Praticien.objects.filter(pk=9, nom="Import Fictif").exists())


class ImportDumpTests(TestCase):
    def test_parse_insert(self):
        from annuaire.mysql_dump import iter_inserts

        sql = "INSERT INTO `praticiens` (`id`, `nom`, `type`) VALUES (1, 'Camille \\'Exemple', 'Psychologue');\n"
        rows = list(iter_inserts(sql))
        self.assertEqual(rows[0][0], "praticiens")
        self.assertEqual(rows[0][2][0][1], "Camille 'Exemple")

    def test_vider_et_import_dans_une_transaction(self):
        from django.core.management import call_command
        from io import StringIO
        import tempfile
        from pathlib import Path

        _praticien(nom="Avant import", adeli="10000000077")
        from annuaire.management.commands.importer_mysql import TABLES

        sql = "".join(f"CREATE TABLE `{table}` (`id` int);\n" for table in TABLES if table != "praticiens")
        sql += (
            "INSERT INTO `praticiens` (`id`, `nom`, `type`, `ville`, `departement`, `telephone`, `statut`) "
            "VALUES (42, 'Apres import', 'Psychologue', 'Lyon', '69', '04 00 00 00 42', 'publie');\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            chemin = Path(tmp) / "dump.sql"
            chemin.write_text(sql, encoding="utf-8")
            call_command("importer_mysql", dump=str(chemin), vider=True, stdout=StringIO())
        self.assertFalse(Praticien.objects.filter(nom="Avant import").exists())
        self.assertTrue(Praticien.objects.filter(nom="Apres import").exists())


class DurcissementTests(TestCase):
    def setUp(self):
        call_command("createcachetable")

    def test_url_javascript_non_rendue(self):
        p = _praticien(site_web="javascript:alert(1)", telephone="04 00 00 00 08", adeli="10000000008")
        p.refresh_from_db()
        self.assertFalse(p.site_web)
        r = self.client.get(f"/praticien/{p.id}")
        self.assertNotContains(r, "javascript:")

    def test_signalement_fiche_masquee_refuse(self):
        cachee = _praticien(nom="Cachee", statut=Praticien.Statut.MASQUEE, adeli="10000000009")
        r = self.client.post(
            "/signaler",
            {
                "id": str(cachee.id),
                "motif": "Doublon",
                "detail": "Cette fiche semble en double avec une autre.",
                "jeton_temps": jeton_formulaire(),
            },
        )
        self.assertEqual(r.status_code, 404)
        self.assertEqual(Signalement.objects.count(), 0)

    def test_jeton_absent_ne_cree_pas_de_suggestion(self):
        payload = _suggestion(nom="Sans jeton")
        payload.pop("jeton_temps")
        r = self.client.post("/suggerer", payload)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SuggestionPraticien.objects.count(), 0)

    def test_sauvegarde_sqlite(self):
        import sqlite3
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.sqlite3"
            src = sqlite3.connect(source)
            src.execute("PRAGMA journal_mode=WAL")
            src.execute("CREATE TABLE t (id INTEGER)")
            src.execute("INSERT INTO t VALUES (1)")
            src.commit()
            cible = Path(tmp) / "copie.sqlite3"
            dst = sqlite3.connect(cible)
            src.backup(dst)
            dst.close()
            src.close()
            relu = sqlite3.connect(cible)
            self.assertEqual(relu.execute("SELECT id FROM t").fetchone()[0], 1)
            relu.close()

    @override_settings(ADMIN_2FA_OBLIGATOIRE=True)
    def test_admin_exige_le_second_facteur(self):
        User = get_user_model()
        user = User.objects.create_superuser("admin2fa", "a@example.org", "MotDePasseLong1!")
        secret = "JBSWY3DPEHPK3PXP"
        AdminTOTP.objects.create(user=user, secret=secret, confirme=True)
        self.client.login(username="admin2fa", password="MotDePasseLong1!")
        r = self.client.get(f"/{settings.ADMIN_PATH}/")
        self.assertEqual(r.status_code, 302)
        self.assertIn(f"/{settings.ADMIN_PATH}/2fa", r.url)
        mauvais = self.client.post(f"/{settings.ADMIN_PATH}/2fa", {"code": "000000"})
        self.assertContains(mauvais, "Code incorrect")
        ok = self.client.post(f"/{settings.ADMIN_PATH}/2fa", {"code": code_totp(secret)})
        self.assertEqual(ok.status_code, 302)
        admin = self.client.get(f"/{settings.ADMIN_PATH}/")
        self.assertEqual(admin.status_code, 200)

    @override_settings(
        ADMIN_ALLOWED_CIDRS=["198.51.100.10/32"],
        BEHIND_PROXY=True,
        TRUSTED_PROXY_CIDRS=["198.51.100.10/32"],
    )
    def test_admin_via_proxy(self):
        ok = self.client.get(f"/{settings.ADMIN_PATH}/login/", REMOTE_ADDR="198.51.100.10")
        self.assertEqual(ok.status_code, 200)
        direct = self.client.get(
            f"/{settings.ADMIN_PATH}/login/",
            REMOTE_ADDR="198.51.100.20",
            HTTP_X_REAL_IP="198.51.100.10",
        )
        self.assertEqual(direct.status_code, 403)

    def test_totp_refuse_chiffres_non_ascii(self):
        from annuaire.totp import code_valide

        self.assertFalse(code_valide("JBSWY3DPEHPK3PXP", "１２３４５６"))
        self.assertFalse(code_valide("JBSWY3DPEHPK3PXP", "12345"))

    @override_settings(ADMIN_2FA_OBLIGATOIRE=True)
    def test_totp_anti_rejeu_et_limite(self):
        User = get_user_model()
        user = User.objects.create_superuser("adminrejeu", "b@example.org", "MotDePasseLong1!")
        secret = "JBSWY3DPEHPK3PXP"
        AdminTOTP.objects.create(user=user, secret=secret, confirme=True)
        self.client.login(username="adminrejeu", password="MotDePasseLong1!")
        code = code_totp(secret)
        premier = self.client.post(f"/{settings.ADMIN_PATH}/2fa", {"code": code})
        self.assertEqual(premier.status_code, 302)
        self.client.logout()
        self.client.login(username="adminrejeu", password="MotDePasseLong1!")
        rejeu = self.client.post(f"/{settings.ADMIN_PATH}/2fa", {"code": code})
        self.assertContains(rejeu, "Code incorrect")
        for _ in range(5):
            self.client.post(f"/{settings.ADMIN_PATH}/2fa", {"code": "000000"})
        bloque = self.client.post(f"/{settings.ADMIN_PATH}/2fa", {"code": "000000"})
        self.assertEqual(bloque.status_code, 429)

    def test_activer_2fa_invalide_les_sessions(self):
        from django.contrib.sessions.models import Session

        User = get_user_model()
        user = User.objects.create_superuser("adminrec", "c@example.org", "MotDePasseLong1!")
        self.client.login(username="adminrec", password="MotDePasseLong1!")
        self.assertTrue(Session.objects.exists())
        call_command("activer_2fa", "adminrec")
        encore = False
        for session in Session.objects.all():
            if str(session.get_decoded().get("_auth_user_id")) == str(user.pk):
                encore = True
        self.assertFalse(encore)

    def test_healthz_local_et_refuse_ailleurs(self):
        ok = self.client.get("/healthz", REMOTE_ADDR="127.0.0.1", HTTP_HOST="evil.example")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.content, b"ok")
        refuse = self.client.get("/healthz", REMOTE_ADDR="203.0.113.9")
        self.assertEqual(refuse.status_code, 403)

    @override_settings(ADMIN_2FA_OBLIGATOIRE=True)
    def test_maintenance_exige_totp(self):
        SiteSetting.set("maintenance_actif", "1")
        User = get_user_model()
        user = User.objects.create_superuser("adminmaint", "d@example.org", "MotDePasseLong1!")
        AdminTOTP.objects.create(user=user, secret="JBSWY3DPEHPK3PXP", confirme=True)
        self.client.login(username="adminmaint", password="MotDePasseLong1!")
        r = self.client.get("/")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.url, "/maintenance")
        session = self.client.session
        session["admin_2fa_ok"] = user.pk
        session.save()
        ouvert = self.client.get("/")
        self.assertEqual(ouvert.status_code, 200)

    def test_retention_sauvegardes_par_date(self):
        import os
        import tempfile
        import time
        from pathlib import Path

        from annuaire.management.commands.sauvegarder_sqlite import Command

        with tempfile.TemporaryDirectory() as tmp:
            dossier = Path(tmp)
            for i in range(5):
                f = dossier / f"annuaire-2026010{i}T000000Z.sqlite3"
                f.write_bytes(b"x")
                age = time.time() - (20 - i) * 86400
                os.utime(f, (age, age))
            Command()._retention(dossier, jours=14, minimum=3)
            restants = list(dossier.glob("annuaire-*.sqlite3"))
            self.assertEqual(len(restants), 3)

    def test_commande_nouveautes_bnf(self):
        from io import StringIO
        from unittest.mock import patch

        from django.core.management import call_command

        docs = [{"titre": "Parution fictive", "annee": 2026, "lien": "https://catalogue.bnf.fr/ark:/12148/demo"}]
        with patch("annuaire.management.commands.actualiser_nouveautes_bnf.telecharger_nouveautes", return_value=docs):
            sortie = StringIO()
            call_command("actualiser_nouveautes_bnf", stdout=sortie)
        self.assertEqual(Livre.objects.filter(type="nouveaute").count(), 1)
        self.assertIn("nouveautes: 1", sortie.getvalue())
        page = self.client.get("/ressources/livres")
        self.assertContains(page, "Parution fictive")
