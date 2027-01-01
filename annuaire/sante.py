"""Lecture de contrôle : aucune donnée n'est renvoyée."""

from __future__ import annotations

from django.db import connection


def base_lisible() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return False
    return True
