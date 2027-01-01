from django import template

from annuaire.texte import url_http_sure

register = template.Library()


@register.filter
def lien_http(valeur):
    return url_http_sure(valeur) or ""


@register.filter
def sans_protocole(valeur):
    lien = url_http_sure(valeur) or ""
    return lien.split("://", 1)[-1]
