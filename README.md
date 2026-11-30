# energie.sillapps.com

Prix de l'électricité du marché day-ahead, heure par heure et quart d'heure par quart d'heure, pour les Pays-Bas, la Belgique, l'Allemagne (zone DE-LU, avec le Luxembourg) et l'Autriche. Site statique en néerlandais, français et allemand, régénéré plusieurs fois par jour par GitHub Actions et servi par GitHub Pages.

Public visé : les gens qui ont un contrat dynamique (Tibber, Frank Energie, Zonneplan, ANWB Energie, Ostrom…) ou qui veulent savoir quand lancer une machine ou charger une voiture.

## Pages

| Type | NL (`/nl/`) | BE néerlandais (`/be/nl/`) | BE français (`/be/fr/`) | DE (`/de/`) | AT (`/at/`) |
|---|---|---|---|---|---|
| Aujourd'hui | `/nl/` | `/be/nl/` | `/be/fr/` | `/de/` | `/at/` |
| Demain | `morgen/` | `morgen/` | `demain/` | `morgen/` | `morgen/` |
| Meilleurs moments (aujourd'hui + demain) | `beste-tijd/` | `beste-tijd/` | `meilleurs-moments/` | `beste-zeit/` | `beste-zeit/` |
| Un mois d'historique | `november-2026/` | `november-2026/` | `novembre-2026/` | `november-2026/` | `november-2026/` (`jaenner-2027/`) |
| Tous les mois + comparaison des 4 pays | `archief/` | `archief/` | `historique/` | `verlauf/` | `verlauf/` |

Plus : `/` (choix du pays, prix moyen du jour et de demain de chaque zone, `x-default`), pages légales et confidentialité en néerlandais (`/nl/colofon/`, `/nl/privacy/`), français (`/be/fr/mentions-legales/`, `/be/fr/confidentialite/`) et allemand (`/de/impressum/`, `/de/datenschutz/`), `404.html`, `sitemap.xml`, `robots.txt`, `CNAME`.

Les versions d'une même page sont reliées par `hreflang` (`nl-NL`, `nl-BE`, `fr-BE`, `de-DE`, `de-AT`, plus `nl` vers les Pays-Bas et `de` vers l'Allemagne). Pas de page par jour passé : l'historique se lit sur la page du mois.

Chaque page de données montre en haut la réponse (moyenne, heure la moins chère, heure la plus chère, et « maintenant » si JavaScript est actif), puis le graphique SVG des quarts d'heure, les meilleures fenêtres de 1, 2, 3 et 4 h, le tableau horaire avec la veille, les 96 quarts d'heure, la comparaison avec hier et le même jour de la semaine passée, le nombre de quarts d'heure à prix négatif.

## Source et licence

- API Energy-Charts du Fraunhofer ISE : `https://api.energy-charts.info/price?bzn=NL` (`BE`, `DE-LU`, `AT`), paramètres `start` et `end` (dates locales, fin incluse). Spécification : <https://api.energy-charts.info/openapi.json>.
- Données : Bundesnetzagentur | SMARD.de, licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Le champ `license_info` de chaque réponse est vérifié : s'il ne contient plus `CC BY 4.0`, la zone est marquée bloquée dans `data/state.json`, ses pages ne sont plus publiées et le workflow échoue (étape « Check data »). Elle se débloque seule quand l'API renvoie de nouveau CC BY 4.0.
- Attribution sur chaque page, dans la langue de la page, avec liens vers SMARD.de, Energy-Charts et la licence, et la mention des transformations (conversion en ct/kWh, moyennes).
- Limite de l'API : 2 requêtes par minute sur `/price`. Le code espace chaque appel de 35 s au moins (`MIN_SECONDS_BETWEEN_CALLS`) et attend 65 s après un HTTP 429.
- Prix affichés : prix de marché, sans taxes ni marge (« kale prijs », « prix de gros », « Börsenstrompreis »), avec une phrase qui dit ce qui s'ajoute. Pour les Pays-Bas seulement, la phrase cite l'energiebelasting 2026 (0,09161 €/kWh hors TVA, tranche 0 à 10 000 kWh) lue le 30/11/2026 sur la page officielle de la Belastingdienst ; le chiffre est dans `ENERGY_TAX_NL` (`energie/render.py`) et ne s'affiche que pour l'année indiquée. Pas de prix tout compris : les marges des fournisseurs n'ont pas pu être vérifiées sur leurs propres pages.

## Données conservées

`data/<ZONE>/<AAAA-MM>.csv` : une ligne par jour local, la date puis un prix en EUR/MWh par quart d'heure à partir de 00:00 heure locale (92 valeurs au passage à l'heure d'été, 100 au retour, 96 sinon ; vide = pas de donnée). Environ 20 Ko par mois et par zone, soit moins de 1 Mo par an pour les 4 zones. Historique rempli du 1/11/2025 au 30/11/2026. Ces fichiers sont aussi publiés tels quels (`/data/NL/2026-11.csv`, lien en bas de chaque page de mois).

`data/state.json` : date de la dernière récupération qui a changé les données (affichée sur les pages) et zones bloquées.

Trou connu dans la source : les Pays-Bas n'ont aucun prix le 21/11/2026 dans Energy-Charts. La page de novembre le signale (« Geen volledige gegevens voor: 21 november »).

## Seuils (pas de page vide)

- Un jour compte s'il a au moins 95 % de ses quarts d'heure (`MIN_DAY_COVERAGE`, `energie/stats.py`). Sinon il n'entre dans aucun calcul et la page du mois le liste comme incomplet.
- Une page de mois n'existe qu'à partir de 7 jours complets (`MIN_MONTH_DAYS`). Avant le 7 du mois, le lien « mois » pointe vers le mois précédent.
- Page de demain avant publication : elle dit à quelle heure les prix arrivent (vers 13:00) et montre aujourd'hui pour comparer. Jamais de prévision.
- Une zone sans aucune donnée ou bloquée pour la licence n'a aucune page.

## Lancer en local

```sh
python3 build.py                 # récupère ce qui manque puis écrit _site/
python3 build.py --no-fetch      # sans réseau
python3 build.py --check         # code 1 si zone bloquée ou données de plus de 48 h
python3 build.py --backfill 2025-11-01 2026-11-30   # refaire l'historique (1 requête par zone et par an)
python3 -m unittest              # tests
python3 -m http.server 8782 --bind 127.0.0.1 -d _site
```

Python 3.9 ou plus, bibliothèque standard seulement.

## Fréquence (`.github/workflows/build.yml`)

- 22:05 et 23:05 UTC : changement de jour (minuit à Bruxelles en été et en hiver).
- Toutes les 30 min de 11:30 à 15:00 UTC : prix du lendemain, publiés vers 12:45-13:00 à Bruxelles.
- Un passage ne contacte l'API que s'il manque aujourd'hui, hier, ou demain après 12 h locale (`needs_fetch`). Il récupère alors 4 jours (avant-hier à demain) par zone, soit 4 requêtes espacées de 35 s.
- Le workflow commit les seuls fichiers de `data/` s'ils ont changé (auteur github-actions). Ces commits quotidiens gardent le dépôt actif (GitHub coupe les crons d'un dépôt public après 60 jours sans activité).
- Dépôt public : minutes Actions gratuites.

## Si la source tombe

- Erreur réseau ou HTTP : le build garde les dernières données valides, régénère le site et note l'erreur dans le journal. Rien n'est effacé, aucune page vide n'est écrite.
- Prix du jour absents : la page du jour dit que les prix ne sont pas encore arrivés et donne le dernier jour connu.
- Données de plus de 48 h (dernier jour complet publié il y a plus de 48 h) : l'étape « Check data » échoue, GitHub envoie un e-mail d'échec.
- Licence changée : voir plus haut, la zone n'est plus publiée et le workflow échoue.

## Mise en ligne (à faire par la session principale)

1. Créer le dépôt public `Sillapps/sillapps-web-energie` et pousser `main`.
2. Settings > Pages : source « GitHub Actions », domaine personnalisé `energie.sillapps.com`, HTTPS forcé (le fichier `CNAME` est déjà écrit dans `_site/`).
3. DNS : un enregistrement `CNAME` `energie` vers `sillapps.github.io`.
4. Lancer le workflow une fois à la main (`workflow_dispatch`), puis ajouter la propriété à la Search Console et y déclarer `https://energie.sillapps.com/sitemap.xml`.

## Réglages dans le code

- `ADS_ENABLED = False` (`energie/render.py`) : les 2 emplacements `<div class="ad-slot">` de chaque page existent mais sont masqués.
- `AFFILIATE` (`energie/render.py`) : lien d'affiliation fournisseur pour les pages DE et AT, vide aujourd'hui donc rien ne s'affiche. Mettre `url` et `name` pour l'activer (marqué « Anzeige », `rel="sponsored"`).
- `ENERGY_TAX_NL` : taux néerlandais par année, à mettre à jour chaque 1er janvier depuis la Belastingdienst (sinon la phrase redevient générale, sans chiffre).

## À faire le jour où AdSense est activé

1. `ADS_ENABLED = True` et le script AdSense dans `ADS_HEAD_SNIPPET` (`energie/render.py`) : un seul endroit pour tout le site. Le CSS rend alors les emplacements visibles (hauteur minimale 280 px, pas de décalage).
2. Mettre la ligne fournie par Google dans le `ads.txt` écrit par `write_site` (`build.py`).
3. Ajouter une plateforme de consentement certifiée par Google (obligatoire pour les visiteurs de l'UE) et ne charger le script qu'après consentement.
4. Réécrire les pages de confidentialité dans les 3 langues (cookies publicitaires, Google comme destinataire, droit d'opposition) et le pied de page (« pas de cookie » ne sera plus vrai).
5. Vérifier que les pages restent sous 80 Ko et sans décalage de mise en page.

## Maintenance mensuelle (10 minutes)

1. Onglet Actions : les derniers passages sont verts ; sinon lire l'étape « Check data ».
2. Ouvrir `/nl/`, `/be/fr/demain/` après 14 h, `/de/beste-zeit/`, `/at/` : chiffres du jour, date et heure de mise à jour correctes.
3. Page du mois écoulé : jours incomplets signalés ? Si un trou vient de la source et a été comblé depuis, `python3 build.py --backfill <début> <fin>` puis commit.
4. `data/state.json` : `blocked` doit être vide.
5. En janvier : mettre à jour `ENERGY_TAX_NL` avec le taux officiel de l'année.
6. Search Console : pages exclues ou erreurs `hreflang`.
