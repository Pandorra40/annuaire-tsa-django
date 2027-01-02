<p align="center">
  <img src="docs/banner.png" alt="Annuaire TSA" width="1280" height="640" />
</p>

# Annuaire TSA — Django

Projet open source communautaire pour les familles concernées par les troubles du spectre autistique (TSA). L’Annuaire TSA est un annuaire gratuit et non commercial de praticiens et d’associations spécialisés en France.

**Site :** [https://www.annuaire-tsa.fr](https://www.annuaire-tsa.fr/)  
**Licence :** [AGPL-3.0](LICENSE) · **Sécurité :** [SECURITY.md](SECURITY.md)

### Pourquoi le passage de Nuxt à Django ?

La version Nuxt fonctionnait bien, mais elle reposait sur des centaines de paquets npm. Pour suivre les failles découvertes dans ces dépendances, il fallait empiler les correctifs (une vingtaine de surcharges `pnpm` à la fin). Or chaque dépendance est une porte d'entrée possible, et le contexte a changé : les attaques ciblées contre des sites français se multiplient, et des outils d'IA rendent la recherche de failles beaucoup plus accessible. Pour un annuaire tenu par une seule personne, la meilleure défense est de réduire ce qu'il faut surveiller.

Django répond à ce besoin. Il protège nativement contre les failles web les plus courantes (injections SQL grâce à son ORM, CSRF, XSS), il inclut une administration complète pour la modération, il publie des versions maintenues sur le long terme, et le projet tient en une dizaine de dépendances Python verrouillées. SQLite suffit pour un site surtout consulté en lecture, et simplifie les sauvegardes.

<p align="center">
  <a href="https://www.annuaire-tsa.fr/"><img alt="Site" src="https://img.shields.io/badge/site-annuaire--tsa.fr-4f46e5?style=for-the-badge"></a>
  <img alt="Licence" src="https://img.shields.io/badge/licence-AGPL--3.0-blue?style=for-the-badge">
  <img alt="Django" src="https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge&logo=django&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-FTS5-003B57?style=for-the-badge&logo=sqlite&logoColor=white">
</p>

## Ce que contient le projet

### 1. Annuaire TSA
Annuaire collaboratif et gratuit de praticiens spécialisés TSA : psychiatres, pédopsychiatres, psychologues, neuropsychologues, orthophonistes, ergothérapeutes et psychomotriciens, ainsi que les structures (cabinets, instituts, centres).

- Recherche par nom, ville, département ou métier, sans tenir compte des accents (plusieurs mots = tous requis)
- Filtres : type de praticien, tranche d’âge, téléconsultation, réalisation de bilans ; recherche et filtres conservés dans l’URL
- Confirmations et signalements par la communauté (erreur, information à corriger, demande de retrait)
- Contact par écrit sur certaines fiches lorsque ce formulaire est activé ; l’adresse e-mail du praticien n’est jamais affichée et il peut désactiver le formulaire
- Suggestion d’une fiche sur **une seule page** (`/suggerer`) : profil famille ou praticien, puis le formulaire ; publication après relecture
- Une page par département (`/departement/XX`) et des pages par ville (`/ville/…`)
- Fiches partageables (Facebook ou copie du lien)
- Identifiant professionnel affiché quand il est connu (RPPS, ADELI, ou SIRET / FINESS pour une structure)
- **Admission** : la suggestion d’un praticien exige un numéro RPPS ou ADELI ainsi qu’un téléphone ou un site web ; pour une structure, SIRET ou FINESS sont acceptés sans être exigés (détail sur `/suggerer` et `/donnees-praticiens`)
- Informations organisées en rubriques (interventions, bilans, formations, expérience, modalités, tarifs, autres)
- Possibilité d’indiquer un second lieu d’exercice
- Sources : Autisme et TND Info Service, Tamis-Autisme, enrichissement manuel et contributions de la communauté

### 2. Associations TSA (`/associations`)
Environ **290** associations spécialisées TSA en France (familles, personnes concernées, professionnels).

- Recherche par nom, ville, département ou service ; filtres par département et par service
- Coordonnées quand elles sont connues (téléphone, e-mail, site), services et public concerné
- Chacun peut proposer une association (`/associations/suggerer`) ; publication après relecture
- Source : Autisme et TND Info Service

### 3. Ressources (`/ressources`)
Livres et vidéos au même niveau dans le menu : deux façons de s’informer, sans hiérarchie.

#### Livres (`/ressources/livres`)
- Une sélection éditoriale de « grands classiques »
- Les parutions récentes, récupérées depuis la BnF (data.bnf.fr) avec `python manage.py actualiser_nouveautes_bnf`
- Les suggestions de la communauté, publiées après relecture
- Recherche et filtres par catégorie
- Suggestion d’un livre sans créer de compte

#### Vidéos (`/ressources/videos`)
Chaînes et vidéos choisies une par une, sans pastille « pour qui » : une ressource peut servir à tout le monde.

- Le lecteur YouTube ne se charge **qu’après un clic** (rien vers Google avant)
- Une chaîne est un lien vers YouTube, pas une vidéo intégrée
- Chaque entrée a une courte description ; recherche disponible

### 4. Centres Ressources Autisme (`/cra`)
**46** entrées publiques : 27 CRA (régionaux et antennes), 16 centres IntimAgir, 2 centres spécialisés et le GNCRA, avec le parcours de diagnostic expliqué.

- Recherche par nom, région, ville ou département ; filtres par type de centre et par région
- Regroupement par région et coordonnées (adresse, téléphone, e-mail, site)
- Parcours de repérage et de diagnostic en trois niveaux
- Données institutionnelles publiques (GNCRA / Autisme et TND Info Service), maintenues avec le site

### 5. Administration et modération
L’administration repose sur l’admin Django. Son chemin est configurable avec la variable d’environnement `DJANGO_ADMIN_PATH`.

- Tableau de bord : fiches publiées, suggestions en attente, fiches en pause, signalements, alertes et refus
- Modération des praticiens, associations et livres : publier, refuser avec un motif, remettre en attente ou mettre en pause
- Gestion des fiches, des vidéos et du formulaire de contact des praticiens
- Traitement des signalements
- Notifications Pushbullet facultatives (suggestions, signalements, messages, échecs de connexion)
- Mode maintenance activable avec un message personnalisé
- Comptes et permissions gérés avec les utilisateurs et groupes de Django

## Stack technique

| Composant | Technologie |
|---|---|
| Application | Django 5.2.20 + Python 3.12 |
| Frontend | Templates Django, CSS Tailwind CSS 4 précompilé, JavaScript natif ; ni npm ni Node pour lancer le site |
| Base de données | SQLite en mode WAL |
| Recherche | SQLite FTS5 côté serveur (praticiens, associations, livres, vidéos), index mis à jour automatiquement |
| Serveur | gunicorn ; fichiers statiques servis par WhiteNoise |
| Courriels | Courriels Django, envoi par SMTP en production, affichage dans la console en développement |
| Hébergement | Auto-hébergé, avec Docker |
| API externe | data.bnf.fr / BnF — SPARQL (nouveautés livres) |
| SEO | `sitemap.xml` et `robots.txt` générés par Django ; les URLs publiques de la version Nuxt sont conservées |

Le CSS compilé est versionné dans `annuaire/static/css/site.css`. Pour le régénérer après une modification des styles, `tools/compiler-css.sh` utilise le binaire autonome de Tailwind.

## Accessibilité

- **A- / A+** — taille de police réglable (4 niveaux)
- **Mode lecture** — police OpenDyslexic sur le contenu et le pied de page, interligne augmenté, animations et transitions coupées
- **Contraste élevé** — noir sur blanc pour les malvoyants
- **Facile à lire (FALC)** — textes alternatifs sur `/apropos`, `/contact` et `/suggerer` ; le bouton n’apparaît que sur ces pages
- Réglages disponibles sur desktop (barre de navigation) et mobile (menu), mémorisés dans le navigateur
- Lien d’accès direct au contenu ; `prefers-reduced-motion` respecté automatiquement (CSS)

## Structure des fichiers

```
.
├── config/
│   ├── settings.py              # Réglages, lus depuis l'environnement
│   ├── urls.py                  # Routes du site
│   └── middleware.py            # En-têtes de sécurité, accès admin, maintenance
├── annuaire/
│   ├── models.py                # Modèles de données
│   ├── views.py                 # Pages publiques et formulaires
│   ├── forms.py                 # Validation des formulaires
│   ├── admin.py / moderation.py # Administration et modération
│   ├── fts.py / search.py       # Index et recherche FTS5
│   ├── management/commands/     # Import, sauvegarde, 2FA, index, démonstration
│   ├── migrations/
│   ├── data/                    # Données des centres
│   └── static/                  # CSS, JavaScript, polices et images
├── templates/                   # Templates Django
├── tests/                       # Tests automatisés
├── docker/                      # Démarrage du conteneur et sauvegardes
├── tools/compiler-css.sh        # Compilation du CSS
├── .github/workflows/ci.yml     # Intégration continue
├── Dockerfile
├── docker-compose.yml           # Construction et lancement en ligne de commande
├── docker-compose.portainer.yml # Stack Portainer, image construite au préalable
├── manage.py
├── requirements.txt             # Dépendances directes
├── requirements.lock            # Dépendances verrouillées avec leurs empreintes
└── .env.example                 # Modèle de configuration locale
```

## Prérequis

- **Python** 3.12 ou plus, avec SQLite et le module FTS5 · **pip**
- **Docker** et Docker Compose (ou Portainer) pour le déploiement

## Développement local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --require-hashes -r requirements.lock

cp .env.example .env   # puis renseigner les valeurs locales, avec DJANGO_DEBUG=1
set -a && source .env && set +a

python manage.py migrate
python manage.py createcachetable
python manage.py charger_demo      # facultatif : données fictives
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Django ne lit pas le fichier `.env` tout seul : il faut le charger dans chaque nouveau terminal. Le site est alors accessible sur `http://127.0.0.1:8000/`, et l’administration sur le chemin défini par `DJANGO_ADMIN_PATH`.

Avec la configuration de `.env.example`, la double authentification est désactivée en local. Pour l’essayer, l’activer dans `.env`, puis lancer `python manage.py activer_2fa NOM_DU_COMPTE`.

Tests :

```bash
DJANGO_DEBUG=1 DJANGO_ANTI_SPAM_AGE_MIN=0 DJANGO_ADMIN_2FA=0 python manage.py test tests
```

Ces réglages ne servent qu’aux tests et au développement local.

### Importer les données de l’ancien site

```bash
python manage.py importer_mysql --dump /chemin/vers/annuaire.sql   # dump MySQL / MariaDB
python manage.py importer_sqlite --source /chemin/vers/annuaire.sqlite3   # copie SQLite de l'ancien site
```

`importer_mysql` peut aussi se connecter directement à une base MySQL / MariaDB (`python manage.py importer_mysql --help`). Chaque import s’exécute dans une transaction. L’option `--vider` efface les tables concernées avant l’import. Les comptes administrateurs de l’ancien site ne sont pas repris : créer un compte avec `createsuperuser`. Aucun fichier de base ou de dump contenant des données réelles ne doit être ajouté au dépôt.

## Hébergement

Le site est **auto-hébergé**. **Le serveur doit être placé derrière un reverse proxy HTTPS ; l’admin doit être servi uniquement sur un hôte dédié et restreint**, et son chemin doit être bloqué sur l’hôte public.

Construire l’image sur le serveur Docker :

```bash
docker build -t annuaire-tsa-django:local .
```

- **Portainer** : créer une stack, coller `docker-compose.portainer.yml` dans l’éditeur web et renseigner les variables d’environnement.
- **Ligne de commande** : créer un fichier `.env` à partir de `.env.example`, adapté à la production, puis lancer `docker compose -f docker-compose.portainer.yml up -d`.

Au démarrage, le conteneur sauvegarde la base existante, applique les migrations, crée la table de cache et reconstruit l’index de recherche. La base et les sauvegardes sont conservées dans deux volumes persistants distincts.

Après le premier démarrage, dans le conteneur du site :

```bash
python manage.py createsuperuser
python manage.py activer_2fa NOM_DU_COMPTE   # seulement si DJANGO_ADMIN_2FA=1
python manage.py verifier_site
```

Si la double authentification est activée, ajouter le secret TOTP à son application d’authentification. En cas de perte du téléphone, relancer `activer_2fa` pour ce compte : le secret est remplacé et ses sessions sont fermées.

Les fichiers Compose fixent le mode production, le fonctionnement derrière un proxy et l’envoi des courriels par SMTP. Dans `docker-compose.portainer.yml`, la double authentification est optionnelle : elle est désactivée par défaut et s’active avec `DJANGO_ADMIN_2FA=1`. Variables à fournir :

| Variable | Rôle |
|---|---|
| `DJANGO_BIND_IP` | Adresse de l’hôte sur laquelle publier le port du conteneur |
| `DJANGO_SECRET_KEY` | Clé secrète de Django |
| `DJANGO_ALLOWED_HOSTS` | Noms d’hôte autorisés à servir le site |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Origines autorisées à envoyer des formulaires |
| `DJANGO_PUBLIC_BASE_URL` | URL publique du site, utilisée dans les courriels et le sitemap |
| `DJANGO_ADMIN_ALLOWED_CIDRS` | Adresses réseau autorisées à joindre l’administration |
| `DJANGO_TRUSTED_PROXY_CIDRS` | Adresses des reverse proxys dont les en-têtes sont acceptés |
| `DJANGO_EMAIL_HOST` | Serveur SMTP |
| `DJANGO_EMAIL_HOST_USER` | Identifiant SMTP |
| `DJANGO_EMAIL_HOST_PASSWORD` | Mot de passe SMTP |

Variables facultatives :

| Variable | Rôle |
|---|---|
| `DJANGO_ADMIN_PATH` | Chemin de l’administration (à définir explicitement) |
| `DJANGO_ADMIN_2FA` | Double authentification de l’administration (`1` pour l’activer, `0` par défaut dans `docker-compose.portainer.yml`) |
| `DJANGO_EMAIL_PORT` | Port du serveur SMTP |
| `DJANGO_DEFAULT_FROM_EMAIL` | Adresse d’expédition des courriels |
| `PUSHBULLET_TOKEN` | Jeton des notifications Pushbullet |

Ne jamais versionner les secrets ni les valeurs de production.

### Sauvegardes et restauration

Un service dédié effectue une sauvegarde quotidienne de la base avec `python manage.py sauvegarder_sqlite`, qui utilise l’API de sauvegarde de SQLite. Une autre copie est faite avant les migrations au démarrage. Par défaut, les copies sont conservées 14 jours, avec toujours au moins les trois plus récentes. Garder aussi une copie sur un autre support.

Pour une sauvegarde manuelle, depuis le conteneur de sauvegarde :

```bash
python manage.py sauvegarder_sqlite --dossier /backups
```

Restauration :

1. Arrêter le service du site et celui des sauvegardes.
2. Conserver une copie de la base actuelle.
3. Remplacer la base du volume de données par la sauvegarde choisie, supprimer les anciens fichiers WAL et partagés (`-wal`, `-shm`), et donner le fichier à l’utilisateur du conteneur.
4. Redémarrer les services, puis lancer `python manage.py verifier_site` et contrôler quelques pages. Si nécessaire, reconstruire l’index avec `python manage.py reconstruire_fts`.

## Sécurité

- Accès à la base via l’ORM Django ; contenu des fiches échappé par les templates
- Administration protégée par mot de passe (Argon2) et filtrage réseau ; double authentification TOTP optionnelle avec `DJANGO_ADMIN_2FA=1` (un code ne peut pas être réutilisé)
- Limitation de débit sur la connexion, les codes TOTP et les formulaires publics
- Formulaires : protection CSRF, piège à robots, délai minimum de saisie, validation des entrées ; seules les URLs HTTP et HTTPS sont acceptées
- En-têtes : CSP, HSTS, protection contre l’intégration dans une autre page, X-Content-Type-Options, Referrer-Policy, Permissions-Policy
- Cookies Secure, HttpOnly et SameSite Strict en production
- En-têtes transmis par un proxy acceptés uniquement depuis les proxys de confiance
- Lien de désactivation du formulaire de contact confirmé par POST
- Conteneurs exécutés sans droits root, avec un système de fichiers en lecture seule, sans privilèges Linux et avec des limites de ressources
- Dépendances verrouillées et installées avec vérification de leurs empreintes
- Intégration continue : tests, `pip-audit`, `manage.py check --deploy` et construction de l’image Docker
- Signalement des failles : [SECURITY.md](SECURITY.md)

## Contribuer

- Bugs et idées : ouvrir une [issue](https://github.com/Pandorra40/annuaire-tsa-django/issues) (pas de faille de sécu en public — voir [SECURITY.md](SECURITY.md))
- Correctifs : fork + branche + pull request ; avant d’ouvrir la PR, lancer les tests
- Le projet est tenu par une seule personne : les retours utilisateurs du site comptent autant que le code

## Historique des versions

Jalons visibles sur le site (le détail fichier par fichier reste dans les commits).

| Version | Contenu |
|---|---|
| V1 | Annuaire TSA — version initiale HTML |
| V2 | Refonte design, signalements et confirmations communautaires |
| V3 | Site Livres TSA intégré |
| V4 | Réécriture Nuxt 4 + Vue 3, admin et sécurité renforcée |
| V4.1 – V4.3 | PWA, accessibilité, pages département, associations, nouveautés livres via la BnF |
| V4.4 – V4.8 | Centres Ressources Autisme, contact par praticien, information RGPD, rubrique `/ressources`, critères d’admission, second lieu d’exercice |
| V4.9 – V4.13.16 | Améliorations UX et SEO, API passée sous Nitro, FALC, mode maintenance, corrections de sécurité |
| Django — janvier 2027 | Migration de Nuxt et MariaDB vers Django et SQLite : templates Django, recherche FTS5, administration et modération intégrées |

## Remerciements

Ce projet avance aussi grâce à ceux qui prennent le temps de tester, de signaler ce qui
ne fonctionne pas, ou de corriger leur fiche. Le code est produit par des LLM (voir
ci-dessous) ; ce que seul un utilisateur du site peut vraiment apporter, c’est de dire
ce qui cloche ou ce qui manque une fois le site utilisé pour de vrai.

- [@1000i100](https://github.com/1000i100) pour avoir signalé que la recherche de
  praticiens ne répondait plus, testée sur deux navigateurs ([#1](https://github.com/Pandorra40/annuaire-tsa/issues/1))

## Vibe coding

Ce projet a été entièrement vibecodé avec [Claude Code](https://claude.ai/code) (IA d'Anthropic) ; il continue aujourd'hui grâce à [Cursor](https://cursor.com) (Grok et Composer). La vision, les choix fonctionnels et les orientations sont humains — le code a été généré par l'IA.

## Licence

Ce projet est sous licence [**GNU Affero General Public License v3.0** (AGPL-3.0)](LICENSE).

Traitement des données : voir les pages légales du site ([mentions](https://www.annuaire-tsa.fr/mentions), [données praticiens](https://www.annuaire-tsa.fr/donnees-praticiens)). Pour toute question : [page de contact](https://www.annuaire-tsa.fr/contact).

Fait avec ♥ pour les familles concernées par les TSA
