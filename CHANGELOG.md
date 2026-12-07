# Changelog - PGVA.CH

Toutes les évolutions notables du projet **PGVA.CH** ([pgva.ch](https://pgva.ch)) sont documentées dans ce fichier.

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
