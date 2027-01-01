from __future__ import annotations

from django import forms

from .admission import (
    a_moyen_contact_publie,
    identifiant_au_format,
    is_valid_praticien_type,
    message_format_identifiant,
    nettoyer_identifiant,
)
from .constantes import (
    AGES_OPTIONS,
    CATEGORIES_LIVRE,
    DELAIS_PRATICIEN,
    DEPARTEMENTS,
    MOTIFS_ASSOCIATION,
    MOTIFS_PRATICIEN,
    MSG_CONTACT_OBLIGATOIRE,
    MSG_RPPS_OBLIGATOIRE,
    TYPES_ASSOCIATION,
    TYPES_PRATICIENS,
    departement_depuis_saisie,
)
from .texte import email_valide, normaliser_url, strip_html

CHAMP = (
    "w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm outline-none "
    "focus:border-indigo-400 focus-visible:outline focus-visible:outline-2 "
    "focus-visible:outline-offset-2 focus-visible:outline-indigo-600 "
    "bg-gray-50 text-gray-900 transition-all"
)
CHAMP_ZONE = (
    "w-full border border-gray-200 rounded-xl px-4 py-3 text-sm outline-none "
    "focus:border-indigo-400 focus-visible:outline focus-visible:outline-2 "
    "focus-visible:outline-offset-2 focus-visible:outline-indigo-600 "
    "bg-gray-50 text-gray-900 resize-y transition-all"
)
CASE = "checkbox-custom mt-0.5 shrink-0"


def styler_champs(form):
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.HiddenInput):
            continue
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs["class"] = CASE
        elif isinstance(widget, forms.Textarea):
            widget.attrs["class"] = CHAMP_ZONE
        elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
            widget.attrs["class"] = CHAMP
        elif isinstance(widget, forms.CheckboxSelectMultiple):
            continue
        else:
            widget.attrs.setdefault("class", CHAMP)


class HoneypotForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        styler_champs(self)

    adresse_complement = forms.CharField(required=False, widget=forms.HiddenInput)
    jeton_temps = forms.CharField(required=False, widget=forms.HiddenInput)


class SuggestionPraticienForm(HoneypotForm):
    role = forms.ChoiceField(
        choices=(("famille", "Une famille, un proche, un visiteur"), ("praticien", "Le praticien lui-même")),
        initial="famille",
        label="Qui remplit ?",
        widget=forms.RadioSelect,
    )
    nom = forms.CharField(max_length=100, label="Nom et prénom")
    type = forms.ChoiceField(
        choices=[("", "— Choisir —")] + [(t, t) for t in TYPES_PRATICIENS],
        label="Type de professionnel",
    )
    ville = forms.CharField(max_length=100, label="Ville")
    code_postal = forms.CharField(max_length=5, label="Code postal")
    adresse = forms.CharField(max_length=255, required=False, label="Adresse")
    ville2 = forms.CharField(max_length=100, required=False, label="Ville")
    code_postal2 = forms.CharField(max_length=5, required=False, label="Code postal")
    adresse2 = forms.CharField(max_length=255, required=False, label="Adresse")
    telephone = forms.CharField(max_length=50, required=False, label="Téléphone")
    site_web = forms.CharField(max_length=255, required=False, label="Site web ou Doctolib")
    teleconsultation = forms.BooleanField(required=False, label="Propose la téléconsultation")
    delai = forms.ChoiceField(
        required=False,
        choices=[("", "— Je ne sais pas —")] + [(d, d) for d in DELAIS_PRATICIEN],
        label="Délai d'attente",
    )
    ages = forms.MultipleChoiceField(
        choices=[(a, a) for a in AGES_OPTIONS],
        widget=forms.CheckboxSelectMultiple,
        label="Public reçu",
    )
    adeli = forms.CharField(max_length=20, required=False, label="Numéro RPPS ou ADELI")
    fait_bilans = forms.BooleanField(required=False, label="Ce praticien réalise des bilans diagnostiques")
    ce_que_je_sais = forms.CharField(
        required=False,
        max_length=800,
        widget=forms.Textarea,
        label="En quelques mots",
    )
    types_intervention = forms.CharField(required=False, max_length=1500, widget=forms.Textarea, label="Types d'intervention")
    bilans = forms.CharField(required=False, max_length=1000, widget=forms.Textarea, label="Bilans")
    formations = forms.CharField(required=False, max_length=1000, widget=forms.Textarea, label="Formations complémentaires")
    experience = forms.CharField(required=False, max_length=1500, widget=forms.Textarea, label="Expérience")
    modalites = forms.CharField(required=False, max_length=800, widget=forms.Textarea, label="Modalités")
    tarifs = forms.CharField(required=False, max_length=500, widget=forms.Textarea, label="Tarifs")
    autres_infos = forms.CharField(required=False, max_length=2000, widget=forms.Textarea, label="Autres informations")
    contact_auteur = forms.EmailField(required=False, label="Votre adresse électronique")
    consentement = forms.BooleanField(
        required=True,
        label="J'accepte que les informations soient utilisées pour alimenter l'annuaire TSA et qu'elles soient visibles publiquement.",
    )

    def clean_site_web(self):
        brut = self.cleaned_data.get("site_web") or ""
        if not brut.strip():
            return ""
        try:
            return normaliser_url(brut) or ""
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc

    def clean_code_postal(self):
        return self._departement_depuis_code(self.cleaned_data.get("code_postal"), "code_postal", obligatoire=True)

    def clean_code_postal2(self):
        brut = (self.cleaned_data.get("code_postal2") or "").strip()
        if not brut:
            return ""
        return self._departement_depuis_code(brut, "code_postal2", obligatoire=False)

    def _departement_depuis_code(self, brut, champ, obligatoire):
        saisie = (brut or "").strip()
        if obligatoire and len("".join(c for c in saisie if c.isdigit())) != 5:
            raise forms.ValidationError("Indiquez un code postal à 5 chiffres.")
        dept = departement_depuis_saisie(saisie)
        if dept not in DEPARTEMENTS:
            raise forms.ValidationError("Code postal non reconnu.")
        return saisie

    def clean(self):
        data = super().clean()
        type_p = data.get("type") or ""
        if type_p and not is_valid_praticien_type(type_p):
            self.add_error("type", "Type de professionnel invalide.")
        ident = nettoyer_identifiant(data.get("adeli"))
        if type_p != "Structure" and not ident:
            self.add_error("adeli", MSG_RPPS_OBLIGATOIRE)
        elif ident and not identifiant_au_format(ident, type_p):
            self.add_error("adeli", message_format_identifiant(type_p))
        data["adeli"] = ident or None
        tel = (data.get("telephone") or "").strip()
        site = data.get("site_web") or ""
        if not a_moyen_contact_publie(tel, site):
            self.add_error("telephone", MSG_CONTACT_OBLIGATOIRE)
        data["departement"] = departement_depuis_saisie(data.get("code_postal"))
        second = any((data.get(c) or "").strip() for c in ("adresse2", "ville2", "code_postal2"))
        if second:
            data["departement2"] = departement_depuis_saisie(data.get("code_postal2")) or None
            if data.get("code_postal2") and data["departement2"] not in DEPARTEMENTS:
                self.add_error("code_postal2", "Code postal non reconnu.")
        else:
            data["adresse2"] = ""
            data["ville2"] = ""
            data["departement2"] = None
        for champ in (
            "adresse", "adresse2", "ville2", "ce_que_je_sais",
            "types_intervention", "bilans", "formations", "experience",
            "modalites", "tarifs", "autres_infos",
        ):
            if data.get(champ):
                data[champ] = strip_html(data[champ])
        if (data.get("role") or "famille") != "praticien":
            data["types_intervention"] = ""
            data["bilans"] = ""
            data["formations"] = ""
            data["experience"] = ""
            data["modalites"] = ""
            data["tarifs"] = ""
            data["autres_infos"] = data.get("ce_que_je_sais") or ""
        return data


class SuggestionAssociationForm(HoneypotForm):
    nom = forms.CharField(max_length=255, label="Nom")
    type_association = forms.ChoiceField(
        required=False,
        choices=[("", "—")] + [(t, t) for t in TYPES_ASSOCIATION],
        label="Type",
    )
    ville = forms.CharField(max_length=100, label="Ville")
    departement = forms.CharField(max_length=10, label="Département")
    adresse = forms.CharField(max_length=255, required=False, label="Adresse")
    telephone = forms.CharField(max_length=50, required=False, label="Téléphone")
    email = forms.EmailField(required=False, label="E-mail public")
    site_web = forms.CharField(max_length=255, required=False, label="Site web")
    services = forms.CharField(max_length=500, required=False, widget=forms.Textarea, label="Services")
    age_public = forms.CharField(max_length=500, required=False, label="Public concerné")
    description = forms.CharField(max_length=2000, required=False, widget=forms.Textarea, label="Description")
    contact_auteur = forms.EmailField(required=False, label="Votre e-mail (facultatif, non publié)")

    def clean_site_web(self):
        brut = self.cleaned_data.get("site_web") or ""
        if not brut.strip():
            return ""
        try:
            return normaliser_url(brut) or ""
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc

    def clean(self):
        data = super().clean()
        for champ in ("adresse", "services", "age_public", "description", "telephone"):
            if data.get(champ):
                data[champ] = strip_html(data[champ])
        return data


class SuggestionLivreForm(HoneypotForm):
    titre = forms.CharField(max_length=200, label="Titre")
    auteur = forms.CharField(max_length=100, label="Auteur")
    annee = forms.IntegerField(required=False, min_value=1900, max_value=2100, label="Année")
    categorie = forms.ChoiceField(
        required=False,
        choices=[("", "—")] + [(c, c) for c in CATEGORIES_LIVRE],
        label="Catégorie",
    )
    description = forms.CharField(max_length=500, required=False, widget=forms.Textarea, label="Description")
    lien = forms.CharField(max_length=255, required=False, label="Lien")
    contact_auteur = forms.EmailField(required=False, label="Votre e-mail (facultatif, non publié)")

    def clean_lien(self):
        brut = self.cleaned_data.get("lien") or ""
        if not brut.strip():
            return ""
        try:
            return normaliser_url(brut) or ""
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc

    def clean_description(self):
        return strip_html(self.cleaned_data.get("description") or "")


class SignalementForm(HoneypotForm):
    motif = forms.ChoiceField(choices=[], label="Motif")
    detail = forms.CharField(required=False, widget=forms.Textarea, max_length=8000, label="Détails")
    contact_auteur = forms.EmailField(required=False, label="Votre e-mail (facultatif, non publié)")

    def __init__(self, *args, association: bool = False, fiche=None, **kwargs):
        super().__init__(*args, **kwargs)
        motifs = MOTIFS_ASSOCIATION if association else MOTIFS_PRATICIEN
        self.fields["motif"].choices = [("", "— Choisir un motif —")] + [(m, m) for m in motifs]
        self.fields["motif"].widget.attrs["class"] = CHAMP
        self.est_association = association
        self.fiche = fiche

    def clean(self):
        from .constantes import MOTIF_CORRECTION, MOTIF_RETRAIT, MOTIF_RETRAIT_ASSOCIATION
        from .signalement import champs_pour, releve_corrections

        data = super().clean()
        motif = data.get("motif") or ""
        detail = strip_html(data.get("detail") or "")
        if motif == MOTIF_CORRECTION and not detail:
            detail = strip_html(self.data.get("detail_correction") or "")
        data["detail"] = detail
        est_retrait = motif in {MOTIF_RETRAIT, MOTIF_RETRAIT_ASSOCIATION}
        if motif == MOTIF_CORRECTION:
            autorises = {c["cle"]: c for c in champs_pour(self.est_association)}
            corrections = {}
            for cle in self.data.getlist("rubrique"):
                if cle not in autorises or cle in corrections:
                    continue
                propose = strip_html(self.data.get(f"corr_{cle}") or "").strip()
                options = autorises[cle].get("options")
                if not propose or (options and propose not in options):
                    self.add_error(
                        None,
                        "Indiquez la nouvelle valeur de chaque rubrique cochée : sans elle, la correction ne peut pas être appliquée.",
                    )
                    return data
                corrections[cle] = propose
            if not corrections:
                self.add_error(None, "Cochez au moins une rubrique à corriger.")
                return data
            releve = releve_corrections(self.fiche, self.est_association, corrections)
            data["detail"] = "\n\n———\n".join(p for p in (releve, detail) if p)
        elif not est_retrait and len(detail) < 10:
            self.add_error("detail", "Merci de décrire ce qui est inexact, et si possible la bonne information.")
        return data


class ContactPraticienForm(HoneypotForm):
    nom = forms.CharField(max_length=100, label="Votre nom")
    email = forms.EmailField(label="Votre adresse email")
    message = forms.CharField(
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 5}),
        label="Votre message",
    )
    consentement = forms.BooleanField(
        required=True,
        label="J’accepte que mon nom, mon email et mon message soient transmis à ce praticien pour qu’il puisse me répondre.",
        error_messages={"required": "Merci de cocher la case avant l’envoi."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["nom"].widget.attrs.update({"placeholder": "Camille Dupont", "autocomplete": "name"})
        self.fields["email"].widget.attrs.update({"placeholder": "vous@exemple.fr", "autocomplete": "email"})
        self.fields["message"].widget.attrs["placeholder"] = (
            "Ex. : disponibilité pour un premier rendez-vous à Bordeaux"
        )

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip()
        if not email_valide(email):
            raise forms.ValidationError("Adresse email invalide — c'est à elle que le praticien répondra.")
        return email
