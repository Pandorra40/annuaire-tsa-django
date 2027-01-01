from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .models import AdminTOTP
from .ratelimit import compte_bloque, enregistrer_echec_compte, reponse_429
from .totp import pas_si_valide

MAX_ECHECS_TOTP = 5
FENETRE_TOTP = 15 * 60


@login_required
@require_http_methods(["GET", "POST"])
def admin_2fa(request):
    if not request.user.is_staff:
        return redirect("/")
    appareil = AdminTOTP.objects.filter(user=request.user, confirme=True).first()
    erreur = ""
    if appareil is None:
        return render(
            request,
            "annuaire/admin_2fa.html",
            {
                "title": "Double authentification",
                "manquant": True,
                "noindex": True,
            },
        )
    if request.method == "POST":
        if compte_bloque(request.user.pk, "totp", MAX_ECHECS_TOTP):
            return reponse_429()
        pas = pas_si_valide(appareil.secret, request.POST.get("code") or "", dernier_pas=appareil.dernier_pas)
        if pas is not None:
            appareil.dernier_pas = pas
            appareil.save(update_fields=["dernier_pas"])
            request.session["admin_2fa_ok"] = request.user.pk
            return redirect("/" + settings.ADMIN_PATH.strip("/") + "/")
        enregistrer_echec_compte(request.user.pk, "totp", FENETRE_TOTP)
        if compte_bloque(request.user.pk, "totp", MAX_ECHECS_TOTP):
            return reponse_429()
        erreur = "Code incorrect."
    return render(
        request,
        "annuaire/admin_2fa.html",
        {"title": "Double authentification", "manquant": False, "erreur": erreur, "noindex": True},
    )
