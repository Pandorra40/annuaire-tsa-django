"""Notifications Pushbullet, sans dépendance supplémentaire. L'échec n'interrompt pas le site."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.core.cache import cache

from .constantes import MOTIF_RETRAIT, MOTIF_RETRAIT_ASSOCIATION, SEUIL_ALERTES

logger = logging.getLogger("annuaire")

SEUIL_ECHECS_LOGIN = 5
FENETRE_ECHECS_LOGIN = 900


def notifier(titre: str, corps: str) -> None:
    token = (getattr(settings, "PUSHBULLET_TOKEN", "") or "").strip()
    if not token:
        return
    payload = json.dumps({"type": "note", "title": titre, "body": corps}).encode("utf-8")
    requete = urllib.request.Request(
        "https://api.pushbullet.com/v2/pushes",
        data=payload,
        method="POST",
        headers={"Access-Token": token, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(requete, timeout=5):
            pass
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        logger.warning("Échec de notification Pushbullet (%s).", exc.__class__.__name__)
        return


def _joignable(contact: str | None) -> str:
    contact = (contact or "").strip()
    return f"réponse possible : {contact}" if contact else "sans moyen de réponse"


def notifier_suggestion_praticien(suggestion) -> None:
    notifier(
        "Nouvelle suggestion — Annuaire TSA",
        f"{suggestion.type} à {suggestion.ville} ({suggestion.departement}) : {suggestion.nom} · {_joignable(suggestion.contact_auteur)}",
    )


def notifier_suggestion_association(suggestion) -> None:
    notifier(
        "Suggestion association — Annuaire TSA",
        f"{suggestion.nom} · {suggestion.ville} ({suggestion.departement}) · {_joignable(suggestion.contact_auteur)}",
    )


def notifier_suggestion_livre(suggestion) -> None:
    notifier(
        "Suggestion livre — Annuaire TSA",
        f"{suggestion.titre} · {suggestion.auteur} · {_joignable(suggestion.contact_auteur)}",
    )


def notifier_signalement(signalement) -> None:
    nom = signalement.praticien_nom or signalement.association_nom or "?"
    if signalement.motif in {MOTIF_RETRAIT, MOTIF_RETRAIT_ASSOCIATION}:
        quoi = (
            "la suppression de sa fiche"
            if signalement.praticien_id
            else "le retrait de la fiche de son association"
        )
        notifier(
            "⚠ Demande de retrait — Annuaire TSA",
            f"{nom} demande {quoi}. Délai légal : un mois maximum.",
        )
    else:
        cible = "praticien" if signalement.praticien_id else "association"
        notifier(
            "Signalement — Annuaire TSA",
            f"{signalement.motif} · {nom} ({cible}) · {_joignable(signalement.contact_auteur)}",
        )
    if not signalement.praticien_id:
        return
    from .models import Signalement

    ouverts = Signalement.objects.filter(
        praticien_id=signalement.praticien_id,
        statut=Signalement.Statut.OUVERT,
    ).count()
    if ouverts == SEUIL_ALERTES:
        notifier("Alerte — Annuaire TSA", f"{nom} : {ouverts} signalements ouverts.")


def notifier_message_contact(praticien_nom: str, nom_visiteur: str) -> None:
    notifier(
        "Message de contact — Annuaire TSA",
        f"{praticien_nom} a reçu un message de {nom_visiteur}.",
    )


def notifier_formulaire_desactive() -> None:
    notifier(
        "Formulaire désactivé — Annuaire TSA",
        "Un praticien a coupé son formulaire de contact via le lien.",
    )


def notifier_echec_login(request) -> None:
    from .ratelimit import client_ip

    ip = client_ip(request)
    cle = f"login-fail:{ip}"
    n = cache.get(cle)
    if n is None:
        cache.set(cle, 1, FENETRE_ECHECS_LOGIN)
        n = 1
    else:
        try:
            n = cache.incr(cle)
        except ValueError:
            cache.set(cle, 1, FENETRE_ECHECS_LOGIN)
            n = 1
    if n >= SEUIL_ECHECS_LOGIN and n % SEUIL_ECHECS_LOGIN == 0:
        notifier(
            "Alertes login admin — Annuaire TSA",
            f"{n} échecs de connexion en 15 min depuis {ip}",
        )
