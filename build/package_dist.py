#!/usr/bin/env python3
# Copyright (C) 2026 DPKoss — SPDX-License-Identifier: AGPL-3.0-or-later
"""
Assemble le dossier public de production ./dist/ pour Cloudflare Pages et les Releases GitHub :
1. Exécute build/update_csp_hash.py --check (zéro CDN tiers + hash CSP SHA-256 à jour dans _headers).
2. Vérifie l'empreinte SHA-256 officielle de vendor/leaflet/leaflet.js (v1.9.4).
3. Vérifie la présence de l'ensemble des ressources ./vendor/ (Tailwind CSS, Leaflet, polices .woff2).
4. Nettoie et recrée ./dist/ en n'y copiant strictement que les fichiers publics de production :
   - index.html
   - og-pgva.png
   - _headers
   - vendor/ (tailwind.css, leaflet/, fonts/)
"""
import base64
import hashlib
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(ROOT, "dist")
UPDATE_CSP_SCRIPT = os.path.join(ROOT, "build", "update_csp_hash.py")

EXPECTED_LEAFLET_JS_SRI = "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="

REQUIRED_ROOT_FILES = [
    "index.html",
    "og-pgva.png",
    "_headers",
]

REQUIRED_VENDOR_FILES = [
    os.path.join("vendor", "tailwind.css"),
    os.path.join("vendor", "leaflet", "leaflet.js"),
    os.path.join("vendor", "leaflet", "leaflet.css"),
    os.path.join("vendor", "fonts", "fonts.css"),
    os.path.join("vendor", "fonts", "inter-var-latin.woff2"),
    os.path.join("vendor", "fonts", "inter-var-latin-ext.woff2"),
    os.path.join("vendor", "fonts", "orbitron-var-latin.woff2"),
    os.path.join("vendor", "fonts", "rajdhani-600-latin.woff2"),
    os.path.join("vendor", "fonts", "rajdhani-600-latin-ext.woff2"),
    os.path.join("vendor", "fonts", "rajdhani-700-latin.woff2"),
    os.path.join("vendor", "fonts", "rajdhani-700-latin-ext.woff2"),
    os.path.join("vendor", "fonts", "share-tech-mono-400-latin.woff2"),
]

FORBIDDEN_IN_DIST = {
    "NEXT_STEPS.md",
    "AUDIT_SECURITE_PLAN_ACTION.md",
    "Lisez moi parking.md",
    "index.old.html",
    "build",
    ".git",
    ".github",
}


def compute_sri_sha256(filepath: str) -> str:
    digest = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return "sha256-" + base64.b64encode(digest.digest()).decode("ascii")


def copy_lf_text_file(src: str, dst: str) -> None:
    with open(src, "r", encoding="utf-8") as f:
        content = f.read().replace("\r\n", "\n")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def main() -> None:
    # 1. Vérification sécurité & synchronisation CSP via update_csp_hash.py --check
    res = subprocess.run([sys.executable, UPDATE_CSP_SCRIPT, "--check"], cwd=ROOT)
    if res.returncode != 0:
        sys.exit(res.returncode)

    # 2. Vérification présence des fichiers requis
    for rel_path in REQUIRED_ROOT_FILES + REQUIRED_VENDOR_FILES:
        abs_path = os.path.join(ROOT, rel_path)
        if not os.path.isfile(abs_path):
            print(f"[ERREUR PACKAGING] Fichier requis introuvable : {rel_path}", file=sys.stderr)
            sys.exit(1)

    # 3. Vérification SHA-256 officielle de Leaflet 1.9.4
    leaflet_js_path = os.path.join(ROOT, "vendor", "leaflet", "leaflet.js")
    actual_sri = compute_sri_sha256(leaflet_js_path)
    if actual_sri != EXPECTED_LEAFLET_JS_SRI:
        print(
            f"[ERREUR SÉCURITÉ] Intégrité SHA-256 invalide pour vendor/leaflet/leaflet.js !\n"
            f"  Attendu : {EXPECTED_LEAFLET_JS_SRI}\n"
            f"  Obtenu  : {actual_sri}",
            file=sys.stderr,
        )
        sys.exit(1)
    print(f"[OK] Intégrité Leaflet 1.9.4 vérifiée : '{actual_sri}'")

    # 4. Nettoyage et recréation stricte de ./dist/
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR, exist_ok=True)

    # Copie normalisée LF pour les fichiers texte critiques, binaire pour les images/polices
    copy_lf_text_file(os.path.join(ROOT, "index.html"), os.path.join(DIST_DIR, "index.html"))
    copy_lf_text_file(os.path.join(ROOT, "_headers"), os.path.join(DIST_DIR, "_headers"))
    shutil.copy2(os.path.join(ROOT, "og-pgva.png"), os.path.join(DIST_DIR, "og-pgva.png"))

    shutil.copytree(
        os.path.join(ROOT, "vendor"),
        os.path.join(DIST_DIR, "vendor"),
        ignore=shutil.ignore_patterns(".*", "Thumbs.db", "desktop.ini", "*.bak", "*.log", "*.map"),
    )

    # 5. Audit final du dossier dist/ généré
    top_entries = set(os.listdir(DIST_DIR))
    leaked = top_entries & FORBIDDEN_IN_DIST
    if leaked:
        print(f"[ERREUR SÉCURITÉ] Fichiers internes détectés dans dist/ : {leaked}", file=sys.stderr)
        sys.exit(1)

    total_files = 0
    total_bytes = 0
    for dirpath, _, filenames in os.walk(DIST_DIR):
        for fn in filenames:
            total_files += 1
            total_bytes += os.path.getsize(os.path.join(dirpath, fn))

    print(
        f"[OK] Dossier ./dist/ assemblé avec succès : "
        f"{total_files} fichiers ({total_bytes / 1024:.1f} Kio)"
    )


if __name__ == "__main__":
    main()
