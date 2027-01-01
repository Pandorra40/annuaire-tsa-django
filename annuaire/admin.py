from contextvars import ContextVar

from django.contrib import admin, messages
from django.contrib.admin import AdminSite
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseNotAllowed
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from django.utils.http import url_has_allowed_host_and_scheme, urlencode

ACTIONS_PUBLIER = {"publier", "publier-suggestion"}
_requete_admin: ContextVar = ContextVar("requete_admin", default=None)

from .models import (
    AssociationEnPause,
    AssociationPubliee,
    ContactJournal,
    LivreMasque,
    LivrePublie,
    PraticienAlerte,
    PraticienContact,
    PraticienEnPause,
    PraticienPublie,
    SignalementATraiter,
    SignalementTraite,
    SiteSetting,
    SuggestionAssociationEnAttente,
    SuggestionAssociationRefusee,
    SuggestionLivreEnAttente,
    SuggestionLivreRefusee,
    SuggestionPraticienEnAttente,
    SuggestionPraticienRefusee,
    Video,
)
from .moderation import (
    marquer_signalement,
    mettre_en_pause,
    publier_fiche,
    publier_suggestion,
    refuser_suggestion,
    remettre_en_attente,
)
from .youtube import id_video_youtube, url_chaine_youtube

ORDRE_ANNUAIRE = [
    "suggestionpraticienenattente",
    "praticienpublie",
    "praticienenpause",
    "suggestionpraticienrefusee",
    "praticienalerte",
    "suggestionassociationenattente",
    "associationpubliee",
    "associationenpause",
    "suggestionassociationrefusee",
    "suggestionlivreenattente",
    "livrepublie",
    "livremasque",
    "suggestionlivrerefusee",
    "signalementatraiter",
    "signalementtraite",
    "video",
    "contactjournal",
    "sitesetting",
]


class AnnuaireAdminSite(AdminSite):
    site_header = "Annuaire TSA — administration"
    site_title = "Annuaire TSA"
    index_title = "Tableau de bord"
    index_template = "admin/index.html"

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context.update(
            {
                "compteurs": _compteurs(),
                "maintenance_actif": SiteSetting.get("maintenance_actif") == "1",
                "maintenance_message": SiteSetting.get("maintenance_message"),
                "maintenance_modifiable": request.user.is_superuser,
            }
        )
        return super().index(request, extra_context)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path("maintenance/", self.admin_view(self.maintenance), name="maintenance_reglage"),
        ]
        return custom + urls

    def login(self, request, extra_context=None):
        response = super().login(request, extra_context)
        if request.method == "POST" and not request.user.is_authenticated:
            from .pushbullet import notifier_echec_login

            notifier_echec_login(request)
        return response

    def maintenance(self, request):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        if not request.user.is_superuser:
            raise PermissionDenied
        SiteSetting.set("maintenance_actif", "1" if request.POST.get("actif") else "0")
        SiteSetting.set("maintenance_message", (request.POST.get("message") or "").strip())
        messages.success(request, "Réglages de maintenance enregistrés.")
        return redirect("admin:index")

    def get_app_list(self, request, app_label=None):
        apps = super().get_app_list(request, app_label)
        annuaire = []
        reste = []
        for app in apps:
            if app["app_label"] == "annuaire":
                modeles = {m["object_name"].lower(): m for m in app["models"]}
                ordonnes = []
                for nom in ORDRE_ANNUAIRE:
                    modele = modeles.get(nom)
                    if not modele:
                        continue
                    modele["name"] = f"{modele['name']} ({_compte(nom)})"
                    ordonnes.append(modele)
                app["models"] = ordonnes
                annuaire.append(app)
            else:
                reste.append(app)
        return annuaire + reste


def _compte(nom: str) -> int:
    from django.apps import apps

    modele = apps.get_model("annuaire", nom)
    return modele.objects.count()


def _compteurs():
    return [
        ("Praticiens publiés", PraticienPublie.objects.count(), "admin:annuaire_praticienpublie_changelist"),
        ("En attente", SuggestionPraticienEnAttente.objects.count(), "admin:annuaire_suggestionpraticienenattente_changelist"),
        ("En pause", PraticienEnPause.objects.count(), "admin:annuaire_praticienenpause_changelist"),
        ("Signalements", SignalementATraiter.objects.count(), "admin:annuaire_signalementatraiter_changelist"),
        ("Alertes", PraticienAlerte.objects.count(), "admin:annuaire_praticienalerte_changelist"),
        ("Refusées", SuggestionPraticienRefusee.objects.count(), "admin:annuaire_suggestionpraticienrefusee_changelist"),
    ]


site = AnnuaireAdminSite(name="admin")
site.register(User, UserAdmin)
site.register(Group, GroupAdmin)


class PraticienContactInline(admin.StackedInline):
    model = PraticienContact
    extra = 0
    fields = ("email", "actif", "consentement", "token_desact")
    readonly_fields = ("token_desact",)
    fk_name = "praticien"


class ModerationAdmin(admin.ModelAdmin):
    change_form_template = "admin/annuaire/change_form.html"
    actions_moderation = ()

    def get_urls(self):
        nom = self.model._meta.model_name
        custom = [
            path(
                "<path:object_id>/moderer/<str:action>/",
                self.admin_site.admin_view(self.moderer),
                name=f"{self.model._meta.app_label}_{nom}_moderer",
            ),
            path(
                "<path:object_id>/refuser/",
                self.admin_site.admin_view(self.refuser),
                name=f"{self.model._meta.app_label}_{nom}_refuser",
            ),
        ]
        return custom + super().get_urls()

    def _retour(self, request):
        cible = request.POST.get("next") or request.GET.get("next") or ""
        if cible and url_has_allowed_host_and_scheme(cible, allowed_hosts={request.get_host()}):
            return cible
        return reverse(f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_changelist")

    def _modele_concret(self):
        return self.model._meta.proxy_for_model or self.model

    def _autorise(self, request, obj, action):
        if not self.has_change_permission(request, obj):
            return False
        concret = self._modele_concret()
        prefixe = f"{concret._meta.app_label}."
        if action in ACTIONS_PUBLIER:
            return request.user.has_perm(f"{prefixe}publier_{concret._meta.model_name}")
        if action == "refuser":
            return request.user.has_perm(f"{prefixe}refuser_{concret._meta.model_name}")
        return True

    def _exiger(self, request, obj, action):
        if not self._autorise(request, obj, action):
            raise PermissionDenied

    def moderer(self, request, object_id, action):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        obj = get_object_or_404(self.model, pk=object_id)
        self._exiger(request, obj, action)
        try:
            self._appliquer(obj, action)
        except ValueError as exc:
            messages.error(request, str(exc))
        else:
            self.log_change(request, obj, f"Modération : {action}")
            messages.success(request, "Statut mis à jour.")
        return redirect(self._retour(request))

    def _appliquer(self, obj, action):
        if action == "publier-suggestion":
            publier_suggestion(obj)
        elif action == "publier":
            publier_fiche(obj)
        elif action == "pause":
            mettre_en_pause(obj)
        elif action == "attente":
            remettre_en_attente(obj)
        elif action == "traiter":
            marquer_signalement(obj, "resolu")
        elif action == "ecarter":
            marquer_signalement(obj, "ignore")
        elif action == "rouvrir":
            marquer_signalement(obj, "ouvert")
        else:
            raise ValueError("Action inconnue.")

    def refuser(self, request, object_id):
        if request.method not in {"GET", "POST"}:
            return HttpResponseNotAllowed(["GET", "POST"])
        obj = get_object_or_404(self.model, pk=object_id)
        self._exiger(request, obj, "refuser")
        motif = ""
        if request.method == "POST":
            motif = request.POST.get("motif") or ""
            try:
                refuser_suggestion(obj, motif)
            except ValueError as exc:
                messages.error(request, str(exc))
            else:
                self.log_change(request, obj, "Modération : refuser")
                messages.success(request, "Suggestion refusée.")
                return redirect(self._retour(request))
        return render(
            request,
            "admin/annuaire/refuser.html",
            {
                **self.admin_site.each_context(request),
                "opts": self.model._meta,
                "original": obj,
                "title": "Refuser",
                "motif": motif,
                "next": request.GET.get("next") or request.POST.get("next") or "",
                "retour": self._retour(request),
            },
        )

    @admin.display(description="Actions")
    def boutons(self, obj):
        request = _requete_admin.get()
        if request is None:
            return ""
        jeton = get_token(request)
        suivant = request.get_full_path()
        morceaux = []
        for action, libelle in self.actions_autorisees(request, obj):
            if action == "refuser":
                url = reverse(
                    f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_refuser",
                    args=[obj.pk],
                )
                morceaux.append(
                    format_html('<a class="button" href="{}?{}">{}</a>', url, urlencode({"next": suivant}), libelle)
                )
                continue
            url = reverse(
                f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_moderer",
                args=[obj.pk, action],
            )
            morceaux.append(
                format_html(
                    '<form method="post" action="{}" style="display:inline">'
                    '<input type="hidden" name="csrfmiddlewaretoken" value="{}">'
                    '<input type="hidden" name="next" value="{}">'
                    '<button type="submit" class="button">{}</button></form>',
                    url,
                    jeton,
                    suivant,
                    libelle,
                )
            )
        return format_html_join(" ", "{}", ((m,) for m in morceaux)) if morceaux else "—"

    def actions_pour(self, obj):
        return self.actions_moderation

    def actions_autorisees(self, request, obj):
        return tuple(
            (action, libelle)
            for action, libelle in self.actions_pour(obj)
            if self._autorise(request, obj, action)
        )

    def get_readonly_fields(self, request, obj=None):
        champs = list(super().get_readonly_fields(request, obj))
        for nom in ("statut", "motif_refus"):
            if hasattr(self.model, nom) and nom not in champs:
                champs.append(nom)
        return champs

    @admin.display(description="Motif du refus")
    def motif_refus_affiche(self, obj):
        return format_html("{}", obj.motif_refus or "—")

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        extra_context = extra_context or {}
        if object_id:
            obj = self.get_object(request, object_id)
            if obj is not None:
                extra_context["actions_moderation"] = self.boutons(obj)
        return super().changeform_view(request, object_id, form_url, extra_context)

    def save_model(self, request, obj, form, change):
        concret = self.model._meta.proxy_for_model
        if concret is None:
            super().save_model(request, obj, form, change)
            return
        if change:
            instance = concret.objects.get(pk=obj.pk)
        else:
            instance = concret()
        for champ in concret._meta.fields:
            if champ.primary_key:
                continue
            setattr(instance, champ.name, getattr(obj, champ.name))
        instance.save()
        obj.pk = instance.pk

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, PraticienContact) and obj.actif and not obj.consentement:
                obj.consentement = timezone.now()
            obj.save()
        formset.save_m2m()
        for obj in formset.deleted_objects:
            obj.delete()


@admin.register(SuggestionPraticienEnAttente, site=site)
class SuggestionPraticienEnAttenteAdmin(ModerationAdmin):
    list_display = ("nom", "type", "ville", "departement", "created_at", "boutons")
    search_fields = ("nom", "ville", "adeli")
    actions_moderation = (("publier-suggestion", "Publier"), ("refuser", "Refuser"))


@admin.register(PraticienPublie, site=site)
class PraticienPublieAdmin(ModerationAdmin):
    list_display = ("nom", "type", "ville", "departement", "confirmations", "boutons")
    list_filter = ("type", "departement", "teleconsultation")
    search_fields = ("nom", "ville", "adeli", "departement")
    inlines = [PraticienContactInline]
    actions_moderation = (("pause", "Mettre en pause"),)


@admin.register(PraticienEnPause, site=site)
class PraticienEnPauseAdmin(ModerationAdmin):
    list_display = ("nom", "type", "ville", "departement", "boutons")
    search_fields = ("nom", "ville", "adeli")
    inlines = [PraticienContactInline]
    actions_moderation = (("publier", "Publier"),)


@admin.register(SuggestionPraticienRefusee, site=site)
class SuggestionPraticienRefuseeAdmin(ModerationAdmin):
    list_display = ("nom", "type", "ville", "motif_refus_affiche", "boutons")
    search_fields = ("nom", "ville", "motif_refus")
    actions_moderation = (("attente", "Remettre en attente"),)


@admin.register(PraticienAlerte, site=site)
class PraticienAlerteAdmin(ModerationAdmin):
    list_display = ("nom", "type", "ville", "nb_signalements", "boutons")
    search_fields = ("nom", "ville")
    inlines = [PraticienContactInline]
    actions_moderation = (("pause", "Mettre en pause"),)

    @admin.display(description="Signalements ouverts")
    def nb_signalements(self, obj):
        return getattr(obj, "nb_signalements", obj.signalements.filter(statut="ouvert").count())


@admin.register(SuggestionAssociationEnAttente, site=site)
class SuggestionAssociationEnAttenteAdmin(ModerationAdmin):
    list_display = ("nom", "ville", "departement", "created_at", "boutons")
    search_fields = ("nom", "ville")
    actions_moderation = (("publier-suggestion", "Publier"), ("refuser", "Refuser"))


@admin.register(AssociationPubliee, site=site)
class AssociationPublieeAdmin(ModerationAdmin):
    list_display = ("nom", "ville", "departement", "type_association", "boutons")
    search_fields = ("nom", "ville", "services")
    actions_moderation = (("pause", "Mettre en pause"),)


@admin.register(AssociationEnPause, site=site)
class AssociationEnPauseAdmin(ModerationAdmin):
    list_display = ("nom", "ville", "departement", "boutons")
    search_fields = ("nom", "ville")
    actions_moderation = (("publier", "Publier"),)


@admin.register(SuggestionAssociationRefusee, site=site)
class SuggestionAssociationRefuseeAdmin(ModerationAdmin):
    list_display = ("nom", "ville", "motif_refus_affiche", "boutons")
    search_fields = ("nom", "ville", "motif_refus")
    actions_moderation = (("attente", "Remettre en attente"),)


@admin.register(SuggestionLivreEnAttente, site=site)
class SuggestionLivreEnAttenteAdmin(ModerationAdmin):
    list_display = ("titre", "auteur", "created_at", "boutons")
    search_fields = ("titre", "auteur")
    actions_moderation = (("publier-suggestion", "Publier"), ("refuser", "Refuser"))


@admin.register(LivrePublie, site=site)
class LivrePublieAdmin(ModerationAdmin):
    list_display = ("titre", "auteur", "annee", "categorie", "type", "boutons")
    list_filter = ("type", "categorie")
    search_fields = ("titre", "auteur")
    actions_moderation = (("pause", "Mettre en pause"),)


@admin.register(LivreMasque, site=site)
class LivreMasqueAdmin(ModerationAdmin):
    list_display = ("titre", "auteur", "boutons")
    search_fields = ("titre", "auteur")
    actions_moderation = (("publier", "Publier"),)


@admin.register(SuggestionLivreRefusee, site=site)
class SuggestionLivreRefuseeAdmin(ModerationAdmin):
    list_display = ("titre", "auteur", "motif_refus_affiche", "boutons")
    search_fields = ("titre", "auteur", "motif_refus")
    actions_moderation = (("attente", "Remettre en attente"),)


@admin.register(SignalementATraiter, site=site)
class SignalementATraiterAdmin(ModerationAdmin):
    list_display = ("motif", "praticien_nom", "association_nom", "created_at", "boutons")
    search_fields = ("motif", "praticien_nom", "association_nom", "detail")
    actions_moderation = (("traiter", "Marquer traité"), ("ecarter", "Écarter"))


@admin.register(SignalementTraite, site=site)
class SignalementTraiteAdmin(ModerationAdmin):
    list_display = ("motif", "praticien_nom", "association_nom", "statut", "created_at", "boutons")
    list_filter = ("statut",)
    search_fields = ("motif", "praticien_nom", "association_nom", "detail")
    actions_moderation = (("rouvrir", "Remettre à traiter"),)


@admin.register(Video, site=site)
class VideoAdmin(admin.ModelAdmin):
    list_display = ("titre", "chaine", "type", "youtube_id")
    list_filter = ("type",)
    search_fields = ("titre", "chaine")

    def save_model(self, request, obj, form, change):
        source = obj.url or ""
        vid = id_video_youtube(source) if source else obj.youtube_id
        chaine = url_chaine_youtube(source) if source else None
        if vid:
            obj.type = Video.Type.VIDEO
            obj.youtube_id = vid
            obj.url = None
        elif chaine:
            obj.type = Video.Type.CHAINE
            obj.url = chaine
            obj.youtube_id = None
        super().save_model(request, obj, form, change)


@admin.register(ContactJournal, site=site)
class ContactJournalAdmin(admin.ModelAdmin):
    list_display = ("praticien", "email_visiteur", "ip", "created_at")
    readonly_fields = ("praticien", "email_visiteur", "ip", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(SiteSetting, site=site)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ("cle", "valeur")
    search_fields = ("cle",)

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


# L'admin Django par défaut reste importable, mais les écrans passent par `site`.
admin.site.site_header = site.site_header
