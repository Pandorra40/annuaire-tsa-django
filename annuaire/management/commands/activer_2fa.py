from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from annuaire.models import AdminTOTP
from annuaire.totp import nouveau_secret, uri_otpauth


def invalider_sessions(user_id: int) -> int:
    n = 0
    for session in Session.objects.filter(expire_date__gte=timezone.now()):
        data = session.get_decoded()
        if str(data.get("_auth_user_id")) == str(user_id):
            session.delete()
            n += 1
    return n


class Command(BaseCommand):
    help = (
        "Crée ou remplace le secret TOTP d'un compte admin, invalide ses sessions, "
        "et affiche le secret une seule fois. Sert aussi de récupération si le téléphone est perdu."
    )

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        User = get_user_model()
        try:
            user = User.objects.get(username=options["username"], is_staff=True)
        except User.DoesNotExist as exc:
            raise CommandError("Compte staff introuvable.") from exc
        secret = nouveau_secret()
        AdminTOTP.objects.update_or_create(
            user=user,
            defaults={"secret": secret, "confirme": True, "dernier_pas": 0},
        )
        n = invalider_sessions(user.pk)
        self.stdout.write("Secret TOTP (à saisir dans l'application, puis à ne plus conserver en clair) :")
        self.stdout.write(secret)
        self.stdout.write(uri_otpauth(secret, user.username))
        self.stdout.write(f"Sessions invalidées : {n}")
