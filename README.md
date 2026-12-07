<div align="center">

<a href="https://pgva.ch">
  <img src="./og-pgva.png" alt="PGVA.CH — Disponibilité temps réel des parkings publics de Genève" width="100%" />
</a>

# PGVA.CH // Parkings Genève Temps Réel (`% SITG`)

**Disponibilité en direct (`%` et places libres) des parkings publics et P+R du canton de Genève sur carte interactive Synthwave / Outrun.**  
*100 % OpenData officiel SITG • Cartographie libre OpenStreetMap • Zéro géolocalisation • Zéro CDN tiers*

[![Live pgva.ch](https://img.shields.io/badge/LIVE-pgva.ch-00f0ff?style=for-the-badge&labelColor=090414)](https://pgva.ch)
[![OpenData SITG](https://img.shields.io/badge/OpenData-SITG%20Gen%C3%A8ve-00ffa3?style=for-the-badge&labelColor=090414)](https://sitg.ge.ch/donnees/otc-parking)
[![Privacy nLPD / RGPD](https://img.shields.io/badge/Vie%20Priv%C3%A9e-0%20Cookie%20%E2%80%A2%200%20CDN-9d4edd?style=for-the-badge&labelColor=090414)](#confidentialit%C3%A9--s%C3%A9curit%C3%A9-nlpd--rgpd)
[![License GNU AGPL v3.0](https://img.shields.io/badge/Licence-GNU%20AGPL%20v3.0-ff2a85?style=for-the-badge&labelColor=090414)](./LICENSE)

</div>

---

> **🇬🇧 English Overview**  
> **PGVA.CH** ([pgva.ch](https://pgva.ch)) is a lightweight, privacy-first, zero-backend web application displaying real-time occupancy (`%` free & available spaces) across public car parks and Park-and-Ride (`P+R`) facilities in **Geneva, Switzerland**. Powered directly by Geneva's official [SITG OpenData](https://sitg.ge.ch/donnees/otc-parking) ArcGIS stream and styled with a custom SVG `feColorMatrix` Synthwave theme over OpenStreetMap, it ships with **100% self-hosted assets (zero third-party CDNs)**, **zero browser geolocation**, **strict SHA-256 Content-Security-Policy**, works out-of-the-box even locally via `file://`, and is protected under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.

---

## ✨ Fonctionnalités clés

- **3 modes de lecture adaptés au mobile comme au desktop** :
  - **`MIXTE` *(par défaut)*** : carte interactive + carrousel horizontal tactile (`scroll-snap`) filtré dynamiquement selon l'emprise zoomée (`map.getBounds()`) et conversion fluide de la molette souris sur ordinateur.
  - **`CARTE`** : exploration plein écran des pilules néon indiquant le `%` disponible en un coup d'œil.
  - **`LISTE`** : grille complète et recherche instantanée sur l'ensemble des parkings genevois.
- **Indicateur principal en `%` & seuils d'alerte personnalisables** :
  - Jauge visuelle immédiate par parking (`DISPO` vert `> 30%`, `TENDU` ambre `2%–30%`, `PLEIN` rouge `< 2%` par défaut, `HORS FLUX` violet `--%`) accompagnée du ratio exact `places libres / capacité`.
  - Légende interactive cliquable permettant d'ajuster ses propres seuils `{ dispo, plein }` avec recalcul instantané et sauvegarde locale.
- **Favoris `★` & sélection bidirectionnelle douce** :
  - Épinglage des parkings habituels en tête de liste (`Cornavin` par défaut) et synchronisation pilule carte ↔ fiche carrousel sans recentrage brutal.
- **Guidage GPS universel en 1 clic (`Y ALLER →`)** :
  - Prise en charge native de **Waze**, **Google Maps**, **Apple Plans** (iOS / CarPlay) et du schéma système **`geo:`**, mémorisable en un clic (avec repli automatique sur une recherche nominative `Parking <nom> Genève` si un ouvrage remonte sans coordonnées).
- **Bascule cartographique `☾ NÉON` / `☀ OSM`** :
  - Passage instantané entre l'ambiance nocturne Synthwave Outrun et le rendu clair d'origine OpenStreetMap.

---

## 🔧 Comment ça marche *(Ingénierie sous le capot)*

### 1. Filtre matriciel SVG `feColorMatrix` isolé sur les tuiles OSM
Au lieu de dépendre d'un fournisseur commercial de tuiles sombres nécessitant une clé API, **PGVA.CH** transforme à la volée les tuiles OpenStreetMap standard via un filtre matriciel SVG `#synthwave-osm` (`feColorMatrix` 4×5 + `feComponentTransfer`) appliqué **exclusivement** au conteneur `.leaflet-tile-pane` :
- Les fonds clairs `(R≈0.95, G≈0.94, B≈0.90)` basculent en bleu-violet nuit Outrun (`#090414` / `#140a29`), le Léman et le Rhône restent profonds, et le réseau routier ressort en traits cyan/lavande contrastés.
- Le panneau `.leaflet-marker-pane` reste totalement hors filtre afin de préserver la colorimétrie exacte des pilules néon (vert `#00ffa3`, ambre `#ffb800`, rouge `#ff2a6d`).

### 2. Sonde `fetch()` anti-faux-positif PNG `403` d'OpenStreetMap
Lors d'une ouverture locale en protocole `file://` (aucun en-tête HTTP `Referer`) ou dans certaines webviews restreintes, `tile.openstreetmap.org` refuse l'accès avec un statut **HTTP 403** dont le corps est **une véritable image PNG valide** (*« 403 Access blocked »*). Une balise `<img>` ou `new Image()` décode ce PNG valide et déclenche `onload` au lieu de `onerror`, remplissant alors la carte de tuiles d'erreur !
- `resolveInitialOsmEndpoint()` bascule en **`0 ms`** vers le serveur suisse officiel **SOSM (`tile.osm.ch`)** dès que `location.protocol === 'file:'`.
- En `http(s):`, une sonde `fetch()` légère (`cache: 'default'` conforme à l'*OSM Tile Usage Policy*, timeout `700 ms`, mémorisée dans `sessionStorage`) vérifie strictement `res.ok && res.status === 200`, complétée par un filet de secours `tileerror` vers **OpenStreetMap France**.

### 3. Géodésie suisse Swisstopo (`LV95 → WGS84`) & résilience des données SITG
Le flux temps réel ArcGIS REST de l'État de Genève (`Parkings_LAST`) présentant parfois des particularités terrain (doublons de capteurs, coordonnées planes suisses ou ruptures momentanées de jointure référentielle `id = -1` renvoyant `capacite = 0`), l'application embarque plusieurs garde-fous :
- **Conversion géodésique Swisstopo `CH1903+ / LV95 → WGS84`** automatique si `E > 2'000'000` et `N > 1'000'000`, suivie d'une validation par *bounding-box* du bassin genevois.
- **Dédoublonnage déterministe** par nom normalisé privilégiant les capteurs actifs (`etat > 0`), dotés d'une capacité valide et d'une mesure réelle `placedisponible`, puis le relevé le plus récent (avec plafonnement anti-dates futures aberrantes à `+1 h`).
- **Transparence totale sur l'état des mesures** : une mesure absente (`null`) passe en `HORS FLUX` (`--%`) plutôt qu'en faux `PLEIN 0%` ; une capacité de secours connue affiche explicitement le badge `cap. réf.` ; un relevé figé depuis plus de 24 h est visuellement atténué (`⚠ Relevé >24h`) sans jamais masquer le parking.

---

## 🔒 Confidentialité & Sécurité (`nLPD` / `RGPD`)

| Garantie | Mise en œuvre technique |
|---|---|
| **Zéro géolocalisation** | Aucun appel à `navigator.geolocation` dans le code + blocage matériel navigateur via `Permissions-Policy: geolocation=()`. |
| **Zéro CDN tiers** | Polices `.woff2` (`Inter`, `Orbitron`, `Rajdhani`, `Share Tech Mono`), `Leaflet 1.9.4` (vérifié par SHA-256) et `Tailwind CSS v3.4.17` pré-compilé sont 100 % auto-hébergés dans `./vendor/`. Aucune requête vers Google Fonts, unpkg ou jsDelivr. |
| **Zéro cookie** | Préférences utilisateur stockées uniquement sur l'appareil (`localStorage`). Audience mesurée de façon agrégée et anonyme sans cookie via *Cloudflare Web Analytics*. |
| **CSP stricte par hash SHA-256** | En-tête `Content-Security-Policy` généré automatiquement par `build/update_csp_hash.py` verrouillant le `<script>` inline au bit près (`sha256-...`), `default-src 'none'`, `object-src 'none'` et `frame-ancestors 'none'`. |

---

## 🚀 Utilisation, Exécution locale & Déploiement

### Option A — Accès immédiat ou exécution hors serveur (`0 installation`)

1. **En ligne** : rendez-vous directement sur **[https://pgva.ch](https://pgva.ch)**.
2. **Archive autonome locale (compatible `file://`)** :
   - Téléchargez la dernière archive `pgva.ch-vX.Y.Z.zip` depuis la page [**Releases**](https://github.com/DPKoss/pgva.ch/releases).
   - Extrayez le dossier et ouvrez simplement `index.html` d'un double-clic dans votre navigateur moderne (aucun serveur web local requis).

### Option B — Depuis les sources & Packaging de production

Le projet ne nécessite **aucun runtime Node.js** pour être vérifié ou assemblé (seul **Python 3.10+** standard est utilisé pour les scripts de contrôle sécurité et de packaging).

```text
pgva.ch/
├── index.html                 # Application complète (HTML5 + CSS Outrun + Vanilla JS commenté en FR)
├── _headers                   # En-têtes de sécurité Cloudflare Pages & CSP SHA-256
├── og-pgva.png                # Vignette OpenGraph / Social Card (1200×630)
├── vendor/                    # Dépendances 100 % auto-hébergées (gardées dans Git, zéro CDN)
│   ├── tailwind.css           # CSS utilitaire compilé et minifié (Tailwind CSS v3.4.17)
│   ├── leaflet/               # Leaflet 1.9.4 (leaflet.js vérifié par SHA-256 + leaflet.css)
│   └── fonts/                 # Polices locales .woff2 + fonts.css
└── build/
    ├── tailwind.config.js     # Configuration du thème néon Synthwave (Tailwind v3)
    ├── tailwind.input.css     # Point d'entrée CSS Tailwind
    ├── update_csp_hash.py     # Audit anti-CDN & calcul/vérification (--check) du hash CSP SHA-256
    └── package_dist.py        # Assemblage propre du dossier ./dist/ prêt à déployer
```

#### Commandes utiles

```bash
# 1. Recalculer le hash CSP SHA-256 dans _headers après modification du <script> de index.html
python build/update_csp_hash.py

# 2. Vérifier en lecture seule l'absence de CDN tiers et la synchronisation CSP (mode CI)
python build/update_csp_hash.py --check

# 3. Assembler le dossier de production ./dist/ (vérifie la CSP + le SHA-256 de Leaflet)
python build/package_dist.py
```

#### Recompiler `vendor/tailwind.css` *(uniquement si de nouvelles classes Tailwind sont ajoutées)*

Téléchargez le binaire autonome officiel **[Tailwind CSS v3.4.17](https://github.com/tailwindlabs/tailwindcss/releases/tag/v3.4.17)** correspondant à votre OS (vérifiez son empreinte dans `sha256sums.txt` — *ne pas utiliser Tailwind v4*), puis exécutez à la racine du dépôt :

```bash
./tailwindcss -c ./build/tailwind.config.js -i ./build/tailwind.input.css -o ./vendor/tailwind.css --minify
```

#### Déploiement sur Cloudflare Pages

- **Build command** : `python3 build/package_dist.py`
- **Build output directory** : `dist`
- **HSTS / HTTPS** : piloté directement en périphérie Cloudflare (*SSL/TLS → Edge Certificates → HSTS*).

---

## 📜 Crédits OpenData & Mentions légales

- **Données temps réel OpenData** : mises à disposition par l'**État de Genève** et l'**Office cantonal des transports (OTC)** via le **Système d'information du territoire à Genève (SITG)** — fiche officielle : [sitg.ge.ch/donnees/otc-parking](https://sitg.ge.ch/donnees/otc-parking).
- **Cartographie** : [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [Swiss OpenStreetMap Association (SOSM — osm.ch)](https://osm.ch/) et [OpenStreetMap France](https://www.openstreetmap.fr/).
- **Clause d'indépendance** : *Projet citoyen open-source indépendant et non commercial. Non affilié à l'État de Genève, à la Fondation des Parkings ni à Genève Aéroport. Les disponibilités temps réel sont affichées à titre purement indicatif selon l'état des capteurs publics.*
- **Licence du code source (`GNU AGPL v3.0`)** : le code original de **PGVA.CH** est distribué sous licence **[GNU Affero General Public License v3.0 (AGPL-3.0)](./LICENSE)** — `Copyright (C) 2026 DPKoss`. Conformément à la **section 13 de l'AGPL v3.0**, toute personne qui modifie ce logiciel ou l'intègre derrière un serveur / service en ligne (SaaS, iframe, portail tiers) doit conserver les attributions d'origine et mettre gratuitement à disposition des utilisateurs finaux l'intégralité du code source correspondant sous la même licence GNU AGPL v3.0. *(Les dépendances tierces auto-hébergées dans `./vendor/` conservent leurs licences respectives : Leaflet en BSD-2-Clause, Tailwind CSS en MIT, polices en SIL OFL 1.1).*
