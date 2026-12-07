# Changelog - PGVA.CH

Toutes les évolutions notables du projet **PGVA.CH** ([pgva.ch](https://pgva.ch)) sont documentées dans ce fichier.

---

## [v1.1.1] - 07.12.2026

### Résilience réseau et protection anti-surcharge du SITG (100 % statique)
- **Backoff exponentiel avec aléa (*jitter*)** : en cas d'indisponibilité ou d'erreur du serveur SITG (`app2.ge.ch`), les tentatives automatiques s'espacent progressivement (`30 s` → `60 s` → `120 s` → `240 s` → `480 s` → plafond `10 min`) avec un aléa de `0 à 15 s` (et respect de l'en-tête HTTP `Retry-After` lorsqu'il est exposé).
- **Verrouillage anti-spam hors ligne persistant (`F5` et multi-onglets)** : ajout d'un délai minimal de `15 s` (`30 s` après un `HTTP 429`) sur le bouton d'en-tête et le bouton « Réessayer » du bandeau d'alerte (`Réessayer (15s)`), enregistré dans `localStorage` (`ge_synth_sitg_backoff_v1`) pour éviter les rafales de requêtes lors de rechargements répétés ou entre plusieurs onglets ouverts.
- **Désynchronisation et retour réseau** : ajout d'un aléa `0–12 s` sur le cycle nominal de `120 s`, étalement aléatoire `1–10 s` lors de la reconnexion du navigateur (`online`), et maintien strict de l'échéance de *backoff* au réveil d'onglet (`visibilitychange`).
- **Hydratation de secours** : si le SITG est injoignable dès l'ouverture mais qu'un relevé antérieur est présent dans `localStorage`, les parkings restent affichés avec le bandeau `HORS LIGNE` et l'ancienneté réelle des données au lieu d'une carte vide.

### Sécurité supply-chain, cache HTTP et CI/CD
- **Contrôle d'intégrité intégral de `./vendor/` (`vendor/SHA256SUMS`)** : vérification SHA-256 des 12 ressources locales (polices `.woff2`, `tailwind.css`, `leaflet.js` officiel 1.9.4 et `leaflet.css` dont le patch local des 3 `background-image: none` est documenté) à la fois dans `build/package_dist.py` et en CI (`sha256sum --check --strict`).
- **Cache-busting automatique en cascade (`?v=<sha256>`)** : injection automatique par `build/package_dist.py` d'empreintes courtes sur les polices `.woff2` dans `dist/vendor/fonts/fonts.css`, puis sur les ressources `./vendor/*` et l'image OpenGraph dans `dist/index.html`, évitant tout affichage désynchronisé malgré le cache longue durée (`immutable`), avec re-vérification du hash CSP inline.
- **Durcissement GitHub Actions & Dependabot** : épinglage de `actions/checkout` par SHA de commit complet (`v4.2.2`) avec `persist-credentials: false`, et suivi mensuel via `.github/dependabot.yml`.

### Aperçu social OpenGraph (Jpegli)
- **Compression Jpegli `4:4:4` (`og-pgva.jpg`)** : ré-encodage de la bannière `1200x630` avec l'encodeur officiel `cjpegli` (`libjxl v0.11.1`, `--distance 0.8`, sous-échantillonnage `4:4:4` sRGB progressif sans bavure sur les contours néon), réduisant le poids de **342,7 Kio à 146,7 Kio (-57,2 %)** pour garantir l'affichage de l'aperçu sur WhatsApp et alléger l'archive publique à ~715 Kio.

---

## [v1.1.0] - 07.12.2026

### Interface et identité visuelle
- **Logo néon tricolore `PGVA.CH`** : remplacement de l'ancien dégradé cyan/blanc/rose par un affichage feu tricolore 2 lettres par 2 lettres sans dégradé (`PG` vert dispo, `VA` orange tendu, `.` neutre, `CH` rouge plein) dans l'en-tête et sur la bannière `og-pgva.png`.
- **Curseurs souris néon (desktop)** : ajout de curseurs SVG Synthwave assortis aux boutons d'action pour le pointeur standard, le survol des éléments cliquables et le déplacement de la carte (`grab` / `grabbing`).
- **Modale `Infos ⓘ`** : passage du bouton GitHub en pleine largeur sous le texte de licence AGPL v3.0 pour éviter tout débordement horizontal.

### Flux SITG, tri et favoris
- **Protection anti-surcharge de l'API SITG** : rafraîchissement automatique réglé sur 2 minutes (`120 s`) et verrouillage de 1 minute (`60 s`) sur l'actualisation manuelle, conservé dans `localStorage` même en cas de rechargements répétés de la page (`F5`).
- **Tri des parkings sans retour de l'API SITG** : lorsque l'API du SITG ne renvoie pas de données actives pour un parking (`HORS FLUX` ou relevé capteur figé côté API depuis plus de 24 h), celui-ci est désormais repoussé en fin de carrousel (`MIXTE`) et de grille (`LISTE`), et exclu du compteur de parkings actifs de la zone.
- **Favoris par défaut** : suppression du favori pré-coché au premier lancement (`Cornavin`), la sélection démarre désormais vide.

### Transparence, documentation et cache
- **Documentation et mentions vie privée** : mise à jour de `README.md`, de la modale `Infos ⓘ` et de `og-pgva.png` (`Zéro Géoloc`) pour préciser clairement l'hébergement CDN Cloudflare Pages, la mesure d'audience Cloudflare Web Analytics et le stockage local des réglages dans `localStorage` (toujours sans géolocalisation navigateur ni appels vers Google Fonts, unpkg ou jsDelivr).
- **Cache HTTP (`_headers`)** : ajout de règles `Cache-Control` explicites pour `/vendor/tailwind.css` et `/og-pgva.png`.

---

## [v1.0.0] - 07.12.2026

- Première version publique open-source sous licence **GNU AGPL v3.0**.
- Carte temps réel des parkings publics et `P+R` du canton de Genève (`%` et places libres) alimentée par le flux OpenData SITG (`Parkings_LAST`) sur fonds OpenStreetMap avec filtre SVG Synthwave `#synthwave-osm`.
- 3 modes (`MIXTE`, `CARTE`, `LISTE`), seuils `%` configurables, favoris, guidage GPS en un clic (`Waze`, `Google Maps`, `Apple Plans`, `geo:`).
- Polices `.woff2`, `Leaflet 1.9.4` et `Tailwind CSS v3.4.17` embarqués dans `./vendor/`, en-têtes CSP SHA-256 (`_headers`) et pipeline CI/Release GitHub Actions.
