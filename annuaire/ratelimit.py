"""Limitation de débit simple, stockée dans le cache Django (table SQLite)."""

from __future__ import annotations

from django.core.cache import cache
from django.http import HttpRequest, HttpResponse

from config.client_ip import client_ip


def trop_de_requetes(request: HttpRequest, action: str, max_hits: int, fenetre: int) -> bool:
    """Limite par IP. Le plafond global n'est consulté ici que s'il est déjà atteint."""
    ip = client_ip(request)
    if _depasse(f"rl:{action}:{ip}", max_hits, fenetre):
        return True
    return _plafond_atteint(f"rl:{action}:global", max_hits * 20)


def noter_envoi_global(action: str, max_hits: int, fenetre: int) -> None:
    """Compte un envoi valide dans le plafond global anti-spam."""
    _depasse(f"rl:{action}:global", max_hits * 20, fenetre)


def _plafond_atteint(cle: str, max_hits: int) -> bool:
    n = cache.get(cle)
    return n is not None and int(n) >= max_hits


def _depasse(cle: str, max_hits: int, fenetre: int) -> bool:
    n = cache.get(cle)
    if n is None:
        cache.set(cle, 1, fenetre)
        return False
    if int(n) >= max_hits:
        return True
    try:
        cache.incr(cle)
    except ValueError:
        cache.set(cle, 1, fenetre)
    return False


def compte_bloque(user_id: int, action: str, max_echecs: int) -> bool:
    n = cache.get(f"rl:{action}:user:{user_id}")
    return n is not None and int(n) >= max_echecs


def enregistrer_echec_compte(user_id: int, action: str, fenetre: int) -> None:
    cle = f"rl:{action}:user:{user_id}"
    n = cache.get(cle)
    if n is None:
        cache.set(cle, 1, fenetre)
        return
    try:
        cache.incr(cle)
    except ValueError:
        cache.set(cle, 1, fenetre)


def reponse_429() -> HttpResponse:
    return HttpResponse("Trop de tentatives. Réessayez plus tard.", status=429, content_type="text/plain; charset=utf-8")


__all__ = ["client_ip", "trop_de_requetes", "noter_envoi_global", "reponse_429"]
