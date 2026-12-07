<div align="center">

<a href="https://pgva.ch">
  <img src="./og-pgva.png" alt="PGVA.CH - Disponibilité temps réel des parkings publics de Genève" width="100%" />
</a>

# PGVA.CH // Parkings Genève Temps Réel (`% SITG`)

Disponibilité en direct (`%` et places libres) des parkings publics et P+R du canton de Genève sur carte Synthwave / Outrun.  
Données ouvertes SITG, cartographie OpenStreetMap, zéro géolocalisation, zéro CDN tiers.

[![Site pgva.ch](https://img.shields.io/badge/SITE-pgva.ch-00f0ff?style=for-the-badge&labelColor=090414)](https://pgva.ch)
[![OpenData SITG](https://img.shields.io/badge/OpenData-SITG%20Gen%C3%A8ve-00ffa3?style=for-the-badge&labelColor=090414)](https://sitg.ge.ch/donnees/otc-parking)
[![Vie privée](https://img.shields.io/badge/Vie%20Priv%C3%A9e-0%20Cookie%20%2F%200%20CDN-9d4edd?style=for-the-badge&labelColor=090414)](#vie-priv%C3%A9e-et-s%C3%A9curit%C3%A9-nlpd--rgpd)
[![Licence GNU AGPL v3.0](https://img.shields.io/badge/Licence-GNU%20AGPL%20v3.0-ff2a85?style=for-the-badge&labelColor=090414)](./LICENSE)

</div>

---

Application web légère et sans backend conçue pour consulter d'un coup d'œil le taux de places libres (`%`) des parkings publics genevois sur mobile comme sur ordinateur. Projet citoyen **vibecodé**, puis audité et durci sur la fiabilité des données, la vie privée et la sécurité.

> **English:** **PGVA.CH** ([pgva.ch](https://pgva.ch)) is a vibe-coded, zero-backend web app showing live parking occupancy (`%` and free spaces) across public car parks and `P+R` facilities in Geneva, Switzerland, powered by official [SITG OpenData](https://sitg.ge.ch/donnees/otc-parking) and OpenStreetMap. All frontend assets are self-hosted (no third-party CDNs, no cookies, no browser geolocation) and work locally over `file://`. Licensed under **GNU AGPL v3.0**.

---

## Fonctionnalités

- **3 modes d'affichage** :
  - `MIXTE` *(par défaut)* : carte interactive + carrousel horizontal tactile (`scroll-snap`) filtré selon la zone visible (`map.getBounds()`), utilisable aussi à la molette souris sur desktop.
  - `CARTE` : vue plein écran des pilules néon indiquant le `%` libre.
  - `LISTE` : grille complète et recherche par nom sur tous les parkings du canton.
- **Indicateur en `%` et seuils réglables** :
  - Affichage principal en `%` avec sous-texte `places libres / capacité`.
  - Seuils personnalisables en cliquant sur la légende (`DISPO > 30%`, `TENDU 2%-30%`, `PLEIN < 2%` par défaut, `HORS FLUX` si capteur coupé).
- **Favoris et sélection croisée** :
  - Épinglage des parkings favoris en tête (`Cornavin` par défaut) et sélection synchronisée entre la carte et les fiches sans recentrage brutal.
- **Guidage GPS en un clic (`Y ALLER`)** :
  - Compatible **Waze**, **Google Maps**, **Apple Plans** (iOS / CarPlay) et protocole système **`geo:`**, mémorisable dans l'appareil (recherche nominative de secours si un parking remonte sans coordonnées).
- **Thème `NÉON` / `OSM`** :
  - Bascule immédiate entre le rendu nocturne Synthwave et les couleurs d'origine OpenStreetMap.

---

## Détails techniques

### Filtre SVG `feColorMatrix` sur les tuiles OSM
Plutôt que d'utiliser un service externe de tuiles sombres avec clé API, les tuiles OpenStreetMap standard sont recolorisées à la volée par un filtre SVG `#synthwave-osm` (`feColorMatrix` + `feComponentTransfer`) appliqué uniquement à `.leaflet-tile-pane`. Les marqueurs situés dans `.leaflet-marker-pane` ne subissent pas le filtre et gardent leurs vraies couleurs d'état (vert, ambre, rouge).

### Sonde `fetch()` contre les blocages PNG `403` d'OpenStreetMap
En ouverture locale (`file://`, donc sans en-tête `Referer`) ou dans certaines webviews, `tile.openstreetmap.org` renvoie une erreur HTTP `403` dont le corps est une vraie image PNG valide (*"403 Access blocked"*). Une balise `<img>` ou `new Image()` décode ce PNG et déclenche `onload` au lieu de `onerror`, ce qui affiche des tuiles d'erreur sur toute la carte.
- En protocole `file:`, l'application bascule immédiatement (`0 ms`) sur le serveur suisse `tile.osm.ch`.
- En `http(s):`, une sonde `fetch()` (`cache: 'default'`, timeout `700 ms`, résultat gardé en `sessionStorage`) vérifie `res.ok && res.status === 200`, avec bascule de secours sur OpenStreetMap France après 3 erreurs tuiles.

### Nettoyage du flux SITG et géodésie suisse (`LV95 -> WGS84`)
Le service ArcGIS REST `Parkings_LAST` du SITG est interrogé toutes les 60 secondes (`AbortController` 15 s, mise en veille automatique quand l'onglet est masqué) :
- Conversion mathématique Swisstopo `CH1903+ / LV95 -> WGS84` si le serveur renvoie des coordonnées planes suisses (`E > 2'000'000`, `N > 1'000'000`) et contrôle par *bounding-box* du bassin genevois.
- Dédoublonnage par nom normalisé (ex. *Mont-Blanc*) privilégiant les entrées actives ayant une capacité et un comptage valides, puis la date capteur la plus récente (plafonnée à `+1 h` contre les horloges décalées).
- Gestion explicite des cas particuliers : une mesure absente (`null`) passe en `HORS FLUX` (`--%`) au lieu d'afficher faussement `PLEIN 0%`, une capacité de secours affiche le badge `cap. réf.`, et une donnée figée depuis plus de 24 h est atténuée visuellement sans masquer le parking.

---

## Vie privée et sécurité (`nLPD` / `RGPD`)

- **Zéro géolocalisation** : aucun appel à `navigator.geolocation` dans le code et blocage navigateur via `Permissions-Policy: geolocation=()`.
- **Zéro CDN tiers** : polices `.woff2` (`Inter`, `Orbitron`, `Rajdhani`, `Share Tech Mono`), `Leaflet 1.9.4` (vérifié par SHA-256) et `Tailwind CSS v3.4.17` pré-compilé sont servis localement depuis `./vendor/`.
- **Zéro cookie** : réglages stockés uniquement dans `localStorage` sur l'appareil ; mesure d'audience anonyme sans cookie via Cloudflare Web Analytics.
- **CSP et en-têtes HTTP** : `Content-Security-Policy` stricte avec hash SHA-256 du script inline générée dans `_headers` (`default-src 'none'`, `object-src 'none'`, `frame-ancestors 'none'`, `X-Content-Type-Options: nosniff`). HTTPS / HSTS géré par Cloudflare.

---

## Utilisation et déploiement

### 1. Utiliser l'application (en ligne ou en local sans serveur)

- **En ligne** : [https://pgva.ch](https://pgva.ch)
- **En local (`file://`)** : télécharger l'archive `pgva.ch-vX.Y.Z.zip` dans [Releases](https://github.com/DPKoss/pgva.ch/releases), décompresser le dossier et ouvrir `index.html` dans un navigateur.

### 2. Travailler depuis les sources

Aucun besoin de Node.js : seuls les scripts Python 3.10+ standard servent à vérifier la CSP et assembler `./dist/`.

```text
pgva.ch/
├── index.html                 # Application complète (HTML5 + CSS + JS commenté en français)
├── _headers                   # En-têtes HTTP Cloudflare Pages et CSP SHA-256
├── og-pgva.png                # Image OpenGraph (1200x630)
├── vendor/                    # Ressources locales versionnées (Tailwind, Leaflet, polices .woff2)
└── build/
    ├── tailwind.config.js     # Configuration Tailwind CSS v3
    ├── tailwind.input.css     # Directives Tailwind
    ├── update_csp_hash.py     # Calcul et vérification (--check) du hash CSP SHA-256
    └── package_dist.py        # Création du dossier de production ./dist/
```

Commandes :

```bash
# Mettre à jour le hash CSP dans _headers après modification du <script> de index.html
python build/update_csp_hash.py

# Vérifier sans écriture l'absence de CDN tiers et la synchronisation CSP
python build/update_csp_hash.py --check

# Assembler le dossier de production ./dist/
python build/package_dist.py
```

Si de nouvelles classes Tailwind sont ajoutées dans `index.html`, recompiler `vendor/tailwind.css` avec le binaire standalone officiel [Tailwind CSS v3.4.17](https://github.com/tailwindlabs/tailwindcss/releases/tag/v3.4.17) :

```bash
./tailwindcss -c ./build/tailwind.config.js -i ./build/tailwind.input.css -o ./vendor/tailwind.css --minify
```

### 3. Déploiement Cloudflare Pages

- **Build command** : `python3 build/package_dist.py`
- **Build output directory** : `dist`
- **HTTPS / HSTS** : géré par Cloudflare.

---

## Crédits et mentions légales

- **Données OpenData** : État de Genève et Office cantonal des transports (OTC) via le Système d'information du territoire à Genève ([sitg.ge.ch/donnees/otc-parking](https://sitg.ge.ch/donnees/otc-parking)).
- **Cartographie** : [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [SOSM (osm.ch)](https://osm.ch/) et [OpenStreetMap France](https://www.openstreetmap.fr/).
- **Indépendance** : Projet citoyen open-source indépendant et non commercial. Non affilié à l'État de Genève, à la Fondation des Parkings ni à Genève Aéroport. Les disponibilités sont affichées à titre indicatif selon l'état des capteurs publics.
- **Licence (`GNU AGPL v3.0`)** : le code original de PGVA.CH est distribué sous licence **[GNU Affero General Public License v3.0 (AGPL-3.0)](./LICENSE)** (`Copyright (C) 2026 DPKoss`). Conformément à la section 13 de l'AGPL v3.0, toute personne qui modifie ce logiciel ou l'exploite derrière un serveur / service web doit conserver les attributions et mettre le code source complet correspondant à disposition des utilisateurs sous la même licence AGPL v3.0. Les ressources tierces présentes dans `./vendor/` gardent leurs licences respectives (`Leaflet` en BSD-2-Clause, `Tailwind CSS` en MIT, polices en SIL OFL 1.1).
