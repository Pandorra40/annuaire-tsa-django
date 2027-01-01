"""Dernières parutions autisme depuis data.bnf.fr, même requête que le site Nuxt."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

MOTS_ANGLAIS = re.compile(
    r"\b(the|and|disorder|developmental|trajectories|children|politics|handbook|"
    r"spectrum disorders|understanding|with|from|toward|guide to)\b",
    re.I,
)
MOTS_PSYCHANALYSE = re.compile(r"\b(psychanaly|lacan|freud|dolto|bettelheim|inconscient|signifiant)", re.I)


def _sparql(annee_min: int) -> str:
    return f"""PREFIX dcterms: <http://purl.org/dc/terms/>
PREFIX bnf-onto: <http://data.bnf.fr/ontology/bnf-onto/>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
SELECT DISTINCT ?w ?titre ?annee ?ean WHERE {{
  ?w dcterms:subject ?s . ?s skos:prefLabel ?l .
  FILTER(CONTAINS(LCASE(STR(?l)), "autisme"))
  ?w dcterms:title ?titre .
  ?w bnf-onto:firstYear ?annee .
  FILTER(?annee >= {annee_min})
  OPTIONAL {{ ?w bnf-onto:ean ?ean . }}
}} ORDER BY DESC(?annee) LIMIT 60"""


def telecharger_nouveautes(annee_min: int | None = None) -> list[dict]:
    annee_min = date.today().year - 3 if annee_min is None else annee_min
    url = "https://data.bnf.fr/sparql?format=json&query=" + urllib.parse.quote(_sparql(annee_min))
    requete = urllib.request.Request(url, headers={"User-Agent": "annuaire-tsa.fr/1.0"})
    try:
        with urllib.request.urlopen(requete, timeout=45) as reponse:
            brut = reponse.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError, UnicodeDecodeError) as exc:
        raise RuntimeError("Impossible de contacter data.bnf.fr") from exc
    try:
        data = json.loads(brut)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Réponse data.bnf.fr invalide") from exc
    bindings = (data.get("results") or {}).get("bindings")
    if not isinstance(bindings, list):
        raise RuntimeError("Réponse data.bnf.fr invalide")

    vus: set[str] = set()
    docs: list[dict] = []
    for binding in bindings:
        titre = str((binding.get("titre") or {}).get("value") or "").strip()
        if not titre:
            continue
        cle = titre.lower()
        if cle in vus:
            continue
        vus.add(cle)
        if MOTS_ANGLAIS.search(titre) or MOTS_PSYCHANALYSE.search(titre):
            continue
        annee_brut = (binding.get("annee") or {}).get("value")
        try:
            annee = int(annee_brut) if annee_brut is not None else None
        except ValueError:
            annee = None
        lien = str((binding.get("w") or {}).get("value") or "").replace("#about", "")
        lien = lien.replace("http://data.bnf.fr/", "https://catalogue.bnf.fr/")
        lien = lien.replace("https://data.bnf.fr/", "https://catalogue.bnf.fr/")
        docs.append({"titre": titre[:200], "annee": annee, "lien": lien[:255]})
        if len(docs) >= 12:
            break
    return docs
