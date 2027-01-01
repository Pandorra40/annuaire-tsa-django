"""Middlewares de sécurité, restriction réseau de l'admin, maintenance."""

from __future__ import annotations

from typing import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect

from config.client_ip import client_ip, ip_dans_cidrs, pair_de_confiance


class HealthzMiddleware:
    """Sonde locale : SELECT 1, uniquement depuis la boucle locale, sans ALLOWED_HOSTS."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.path == "/healthz":
            pair = request.META.get("REMOTE_ADDR") or ""
            if pair not in {"127.0.0.1", "::1"}:
                return HttpResponseForbidden("healthz réservé à la boucle locale.")
            from django.db import connection

            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
            except Exception:
                return HttpResponse("db down", status=503, content_type="text/plain")
            return HttpResponse("ok", content_type="text/plain")
        if request.path in {"/sante", "/sante/"}:
            from annuaire.sante import base_lisible

            if base_lisible():
                return HttpResponse(status=200)
            return HttpResponse(status=503)
        return self.get_response(request)


class TrustedProxyHeadersMiddleware:
    """Retire les en-têtes proxy si le pair n'est pas un reverse proxy de confiance."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if not pair_de_confiance(request):
            request.META.pop("HTTP_X_FORWARDED_PROTO", None)
            request.META.pop("HTTP_X_FORWARDED_HOST", None)
            request.META.pop("HTTP_X_FORWARDED_FOR", None)
            request.META.pop("HTTP_X_REAL_IP", None)
        return self.get_response(request)


class SecurityHeadersMiddleware:
    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        admin_prefix = "/" + settings.ADMIN_PATH.strip("/")
        admin = request.path == admin_prefix or request.path.startswith(admin_prefix + "/")
        script = "script-src 'self' 'unsafe-inline'" if admin else "script-src 'self'"
        style = "style-src 'self' 'unsafe-inline'" if admin else "style-src 'self'"
        response.headers.setdefault(
            "Content-Security-Policy",
            "; ".join(
                [
                    "default-src 'self'",
                    script,
                    style,
                    "img-src 'self' data:",
                    "font-src 'self'",
                    "connect-src 'self'",
                    "frame-src https://www.youtube-nocookie.com",
                    "frame-ancestors 'none'",
                    "base-uri 'self'",
                    "form-action 'self'",
                ]
            ),
        )
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        if "Server" in response.headers:
            del response.headers["Server"]
        return response


class AdminNetworkMiddleware:
    """Refuse l'admin hors des CIDR configurés (ex. réseau privé)."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response
        self.prefix = "/" + settings.ADMIN_PATH.strip("/")

    def __call__(self, request: HttpRequest) -> HttpResponse:
        path = request.path
        if path == self.prefix or path.startswith(self.prefix + "/"):
            cidrs = settings.ADMIN_ALLOWED_CIDRS
            if not cidrs:
                if settings.ADMIN_RESEAU_OBLIGATOIRE:
                    return HttpResponseForbidden("Accès à l'administration refusé depuis ce réseau.")
            elif not ip_dans_cidrs(request.META.get("REMOTE_ADDR") or "", cidrs):
                # Derrière un reverse proxy, REMOTE_ADDR est l'adresse de ce proxy.
                # La liste d'accès du vhost admin reste la barrière côté visiteurs.
                return HttpResponseForbidden("Accès à l'administration refusé depuis ce réseau.")
        return self.get_response(request)


class AdminRequeteMiddleware:
    """Expose la requête courante aux boutons admin, le temps du rendu."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        from annuaire.admin import _requete_admin

        jeton = _requete_admin.set(request)
        try:
            return self.get_response(request)
        finally:
            _requete_admin.reset(jeton)


class AdminLoginRateLimitMiddleware:
    """Limite les POST de connexion admin, comme le site Nuxt (10 / 15 min)."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response
        self.login_path = "/" + settings.ADMIN_PATH.strip("/") + "/login/"

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.method == "POST" and request.path.rstrip("/") == self.login_path.rstrip("/"):
            from annuaire.ratelimit import reponse_429, trop_de_requetes

            from annuaire.ratelimit import noter_envoi_global

            if trop_de_requetes(request, "auth_login", 10, 900):
                return reponse_429()
            noter_envoi_global("auth_login", 10, 900)
        return self.get_response(request)


class AdminTOTPMiddleware:
    """Après le mot de passe, exige le code TOTP avant d'ouvrir l'admin."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response
        base = "/" + settings.ADMIN_PATH.strip("/")
        self.prefix = base
        self.libres = {base + "/login", base + "/login/", base + "/2fa", base + "/2fa/"}

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if not getattr(settings, "ADMIN_2FA_OBLIGATOIRE", False):
            return self.get_response(request)
        path = request.path
        if not (path == self.prefix or path.startswith(self.prefix + "/")):
            return self.get_response(request)
        if path.rstrip("/") in {p.rstrip("/") for p in self.libres} or path.startswith(self.prefix + "/login"):
            return self.get_response(request)
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated or not user.is_staff:
            return self.get_response(request)
        if request.session.get("admin_2fa_ok") == user.pk:
            return self.get_response(request)
        return redirect("/" + settings.ADMIN_PATH.strip("/") + "/2fa")


class StripTrailingSlashMiddleware:
    """Les URLs publiques du site Nuxt n'ont pas de slash final."""

    def __init__(self, get_response: Callable):
        self.get_response = get_response
        self.admin_prefix = "/" + settings.ADMIN_PATH.strip("/")

    def __call__(self, request: HttpRequest) -> HttpResponse:
        path = request.path
        if (
            request.method in {"GET", "HEAD"}
            and path != "/"
            and path.endswith("/")
            and not path.startswith(self.admin_prefix + "/")
            and path != self.admin_prefix + "/"
            and not path.startswith("/static/")
        ):
            cible = path.rstrip("/")
            if request.META.get("QUERY_STRING"):
                cible = f"{cible}?{request.META['QUERY_STRING']}"
            return redirect(cible, permanent=True)
        return self.get_response(request)


class MaintenanceMiddleware:
    def __init__(self, get_response: Callable):
        self.get_response = get_response
        self.admin_prefix = "/" + settings.ADMIN_PATH.strip("/")

    def __call__(self, request: HttpRequest) -> HttpResponse:
        path = request.path
        if self._bypass(path, request):
            return self.get_response(request)

        from annuaire.models import SiteSetting

        try:
            actif = SiteSetting.get("maintenance_actif") == "1"
        except Exception:
            return self.get_response(request)

        if not actif:
            return self.get_response(request)

        if path.startswith("/api/"):
            response = HttpResponse(
                '{"error":"maintenance"}',
                status=503,
                content_type="application/json",
            )
        elif path == "/maintenance":
            return self.get_response(request)
        else:
            response = redirect("/maintenance")
            response.status_code = 302

        response["Retry-After"] = "3600"
        return response

    def _bypass(self, path: str, request: HttpRequest) -> bool:
        if path in {"/maintenance", "/robots.txt", "/sitemap.xml", "/favicon.ico", "/healthz", "/sante", "/sante/"}:
            return True
        if path.startswith("/static/"):
            return True
        if path == self.admin_prefix or path.startswith(self.admin_prefix + "/"):
            return True
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated or not user.is_staff:
            return False
        if not getattr(settings, "ADMIN_2FA_OBLIGATOIRE", False):
            return True
        return request.session.get("admin_2fa_ok") == user.pk
