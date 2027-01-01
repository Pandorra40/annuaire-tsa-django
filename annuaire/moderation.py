"""Changements de statut du back-office. Les sauvegardes passent par le modèle concret pour l'index de recherche."""

from __future__ import annotations

from django.db import transaction

from .models import (
    Association,
    Livre,
    Praticien,
    Signalement,
    SuggestionAssociation,
    SuggestionLivre,
    SuggestionPraticien,
)


def publier_suggestion(suggestion):
    modele = suggestion._meta.proxy_for_model or type(suggestion)
    if modele not in {SuggestionPraticien, SuggestionAssociation, SuggestionLivre}:
        raise ValueError("Suggestion inconnue.")
    with transaction.atomic():
        obj = modele.objects.select_for_update().get(pk=suggestion.pk)
        if obj.statut != "en_attente":
            raise ValueError("Seule une fiche en attente peut être publiée.")
        return obj.publier()


def refuser_suggestion(suggestion, motif: str):
    motif = (motif or "").strip()
    if not motif:
        raise ValueError("Indiquez le motif du refus.")
    modele = suggestion._meta.proxy_for_model or type(suggestion)
    obj = modele.objects.get(pk=suggestion.pk)
    if obj.statut != "en_attente":
        raise ValueError("Seule une fiche en attente peut être refusée.")
    obj.statut = "refuse"
    obj.motif_refus = motif
    obj.save(update_fields=["statut", "motif_refus"])
    return obj


def remettre_en_attente(suggestion):
    modele = suggestion._meta.proxy_for_model or type(suggestion)
    obj = modele.objects.get(pk=suggestion.pk)
    if obj.statut != "refuse":
        raise ValueError("Seule une fiche refusée peut être remise en attente.")
    obj.statut = "en_attente"
    obj.save(update_fields=["statut"])
    return obj


def publier_fiche(fiche):
    modele = fiche._meta.proxy_for_model or type(fiche)
    obj = modele.objects.get(pk=fiche.pk)
    obj.statut = "publie"
    obj.save(update_fields=["statut"])
    return obj


def mettre_en_pause(fiche):
    modele = fiche._meta.proxy_for_model or type(fiche)
    obj = modele.objects.get(pk=fiche.pk)
    if isinstance(obj, Livre):
        obj.statut = Livre.Statut.MASQUE
    elif isinstance(obj, Association):
        obj.statut = Association.Statut.MASQUEE
    elif isinstance(obj, Praticien):
        obj.statut = Praticien.Statut.MASQUEE
    else:
        raise ValueError("Fiche inconnue.")
    obj.save(update_fields=["statut"])
    return obj


def marquer_signalement(signalement, statut: str):
    if statut not in {Signalement.Statut.RESOLU, Signalement.Statut.IGNORE, Signalement.Statut.OUVERT}:
        raise ValueError("Statut de signalement inconnu.")
    obj = Signalement.objects.get(pk=signalement.pk)
    obj.statut = statut
    obj.save(update_fields=["statut"])
    return obj
