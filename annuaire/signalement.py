"""Rubriques corrigeables d'une fiche, alignées sur la page Signaler du site Nuxt."""

from __future__ import annotations

from .constantes import DELAIS_PRATICIEN

CHAMPS_PRATICIEN = (
    {"cle": "telephone", "label": "Téléphone", "lignes": 1},
    {"cle": "site_web", "label": "Site web ou prise de rendez-vous", "lignes": 1},
    {"cle": "delai", "label": "Délai d'attente", "type": "select", "options": DELAIS_PRATICIEN},
    {"cle": "teleconsultation", "label": "Téléconsultation", "type": "select", "options": ("Oui", "Non")},
    {"cle": "adresse", "label": "Adresse (1er lieu)", "lignes": 1},
    {"cle": "ville", "label": "Ville (1er lieu)", "lignes": 1},
    {"cle": "departement", "label": "Département (1er lieu)", "lignes": 1},
    {"cle": "adresse2", "label": "Adresse (2e lieu)", "lignes": 1},
    {"cle": "ville2", "label": "Ville (2e lieu)", "lignes": 1},
    {"cle": "departement2", "label": "Département (2e lieu)", "lignes": 1},
    {"cle": "tarifs", "label": "Tarifs", "lignes": 1},
    {"cle": "types_intervention", "label": "Types d'intervention", "lignes": 3},
    {
        "cle": "fait_bilans",
        "label": "Réalise des bilans diagnostiques (badge)",
        "type": "select",
        "options": ("Oui", "Non — oriente vers un CRA ou un confrère", "Non renseigné"),
    },
    {"cle": "bilans", "label": "Bilans (détail : ADOS, ADI-R…)", "lignes": 2},
    {"cle": "formations", "label": "Formations complémentaires", "lignes": 2},
    {"cle": "experience", "label": "Expérience", "lignes": 2},
    {"cle": "modalites", "label": "Modalités", "lignes": 2},
    {"cle": "autres_infos", "label": "Autres informations", "lignes": 3},
)

CHAMPS_ASSOCIATION = (
    {"cle": "nom", "label": "Nom de l'association", "lignes": 1},
    {"cle": "description", "label": "Présentation", "lignes": 3},
    {"cle": "telephone", "label": "Téléphone", "lignes": 1},
    {"cle": "email", "label": "Adresse email", "lignes": 1},
    {"cle": "site_web", "label": "Site web", "lignes": 1},
    {"cle": "adresse", "label": "Adresse", "lignes": 1},
    {"cle": "ville", "label": "Ville", "lignes": 1},
    {"cle": "services", "label": "Services proposés", "lignes": 2},
    {"cle": "age_public", "label": "Public concerné", "lignes": 1},
)

GROUPES_PRATICIEN = (
    ("Contact & délai", ("telephone", "site_web", "delai", "teleconsultation")),
    ("Lieux", ("adresse", "ville", "departement", "adresse2", "ville2", "departement2")),
    (
        "Pratique",
        (
            "tarifs",
            "types_intervention",
            "fait_bilans",
            "bilans",
            "formations",
            "experience",
            "modalites",
            "autres_infos",
        ),
    ),
)

GROUPES_ASSOCIATION = (
    ("Identité", ("nom", "description")),
    ("Contact & lieu", ("telephone", "email", "site_web", "adresse", "ville")),
    ("Offre", ("services", "age_public")),
)


def champs_pour(association: bool):
    return CHAMPS_ASSOCIATION if association else CHAMPS_PRATICIEN


def groupes_pour(association: bool):
    champs = {c["cle"]: c for c in champs_pour(association)}
    groupes = GROUPES_ASSOCIATION if association else GROUPES_PRATICIEN
    return [
        {"titre": titre, "champs": [champs[cle] for cle in cles if cle in champs]}
        for titre, cles in groupes
    ]


def valeur_actuelle(fiche, cle: str) -> str:
    if fiche is None:
        return "Non renseigné"
    valeur = getattr(fiche, cle, None)
    if cle == "teleconsultation":
        if valeur is True:
            return "Oui"
        if valeur is False:
            return "Non"
        return "Non renseigné"
    if cle == "fait_bilans":
        if valeur == 1:
            return "Oui"
        if valeur == 0:
            return "Non — oriente vers un CRA ou un confrère"
        return "Non renseigné"
    texte = valeur.strip() if isinstance(valeur, str) else ""
    return texte or "Non renseigné"


def releve_corrections(fiche, association: bool, corrections: dict[str, str]) -> str:
    labels = {c["cle"]: c["label"] for c in champs_pour(association)}
    blocs = []
    for cle, propose in corrections.items():
        blocs.append(
            f"{labels.get(cle, cle)}\n  actuel  : {valeur_actuelle(fiche, cle)}\n  corrigé : {propose}"
        )
    return "\n\n".join(blocs)
