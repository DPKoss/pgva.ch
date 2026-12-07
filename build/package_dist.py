#!/usr/bin/env python3
# Copyright (C) 2026 DPKoss — SPDX-License-Identifier: AGPL-3.0-or-later
"""
Assemble le dossier public de production ./dist/ pour Cloudflare Pages et les Releases GitHub :
1. Exécute build/update_csp_hash.py --check (zéro CDN tiers + hash CSP SHA-256 à jour dans _headers).
2. Vérifie l'intégrité SHA-256 de l'intégralité de ./vendor/ via vendor/SHA256SUMS
   (ou le régénère si --update-vendor-sums est passé après recompilation de vendor/tailwind.css),
   ainsi que l'empreinte SRI officielle de vendor/leaflet/leaflet.js (v1.9.4).
3. Nettoie et recrée ./dist/ en n'y copiant strictement que les 15 fichiers publics de production.
4. Applique un versionnage automatique par empreinte courte (?v=<sha256[:10]>) en cascade :
   - dans dist/vendor/fonts/fonts.css sur chaque police .woff2 ;
   - dans dist/index.html sur chaque ressource ./vendor/* et sur https://pgva.ch/og-pgva.jpg ;
   puis vérifie que le hash CSP du <script> inline de dist/index.html reste identique à dist/_headers.
"""
import argparse
import base64
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(ROOT, "dist")
VENDOR_DIR = os.path.join(ROOT, "vendor")
VENDOR_SUMS_FILE = os.path.join(VENDOR_DIR, "SHA256SUMS")
UPDATE_CSP_SCRIPT = os.path.join(ROOT, "build", "update_csp_hash.py")

EXPECTED_LEAFLET_JS_SRI = "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo="

REQUIRED_ROOT_FILES = [
    "index.html",
    "og-pgva.jpg",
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

HTML_VENDOR_ASSET_RE = re.compile(r'(href|src)="(\./vendor/[^"?#]+)"')
HTML_OG_IMAGE_RE = re.compile(r'(https://pgva\.ch/og-pgva\.jpg)(?=[?"\'])')
FONTS_CSS_URL_RE = re.compile(r"url\('(\./[^'?#]+\.woff2)'\)")


def sha256_hex(filepath: str) -> str:
    digest = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compute_sri_sha256(filepath: str) -> str:
    raw = bytes.fromhex(sha256_hex(filepath))
    return "sha256-" + base64.b64encode(raw).decode("ascii")


def collect_actual_vendor_hashes() -> dict[str, str]:
    root_path = pathlib.Path(ROOT)
    vendor_path = pathlib.Path(VENDOR_DIR)
    ignore_names = {"SHA256SUMS", "Thumbs.db", "desktop.ini", ".DS_Store"}
    actual: dict[str, str] = {}
    for p in sorted(vendor_path.rglob("*")):
        if not p.is_file():
            continue
        if p.name in ignore_names or p.name.startswith(".") or p.suffix in {".bak", ".log", ".map"}:
            continue
        rel_posix = p.relative_to(root_path).as_posix()
        actual[rel_posix] = sha256_hex(str(p))
    return actual


def write_vendor_sha256sums() -> None:
    actual = collect_actual_vendor_hashes()
    lines = [f"{digest}  {rel_posix}" for rel_posix, digest in sorted(actual.items())]
    with open(VENDOR_SUMS_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[OK] Manifeste mis à jour : vendor/SHA256SUMS ({len(lines)} fichiers)")


def verify_vendor_sha256sums() -> None:
    if not os.path.isfile(VENDOR_SUMS_FILE):
        print(
            "[ERREUR SÉCURITÉ] Manifeste vendor/SHA256SUMS introuvable. "
            "Exécutez : python build/package_dist.py --update-vendor-sums",
            file=sys.stderr,
        )
        sys.exit(1)

    expected: dict[str, str] = {}
    with open(VENDOR_SUMS_FILE, "r", encoding="utf-8") as f:
        for lineno, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line:
                continue
            m = re.match(r"^([0-9a-f]{64})  (vendor/.+)$", line)
            if not m:
                print(
                    f"[ERREUR SÉCURITÉ] Format invalide dans vendor/SHA256SUMS (ligne {lineno}) : {line}",
                    file=sys.stderr,
                )
                sys.exit(1)
            digest, rel_posix = m.group(1), m.group(2)
            if rel_posix in expected:
                print(
                    f"[ERREUR SÉCURITÉ] Entrée dupliquée dans vendor/SHA256SUMS : {rel_posix}",
                    file=sys.stderr,
                )
                sys.exit(1)
            expected[rel_posix] = digest

    actual = collect_actual_vendor_hashes()

    missing_from_manifest = sorted(set(actual.keys()) - set(expected.keys()))
    missing_on_disk = sorted(set(expected.keys()) - set(actual.keys()))
    if missing_from_manifest or missing_on_disk:
        print(
            f"[ERREUR SÉCURITÉ] Désynchronisation des fichiers suivis par vendor/SHA256SUMS :\n"
            f"  Non référencés dans SHA256SUMS : {missing_from_manifest}\n"
            f"  Introuvables sur le disque     : {missing_on_disk}",
            file=sys.stderr,
        )
        sys.exit(1)

    mismatches = [
        (rel, expected[rel], actual[rel])
        for rel in sorted(expected.keys())
        if expected[rel] != actual[rel]
    ]
    if mismatches:
        for rel, exp_h, act_h in mismatches:
            print(
                f"[ERREUR SÉCURITÉ] Empreinte SHA-256 modifiée pour {rel} :\n"
                f"  Attendu : {exp_h}\n"
                f"  Obtenu  : {act_h}",
                file=sys.stderr,
            )
        print(
            "Si cette modification est volontaire, exécutez : python build/package_dist.py --update-vendor-sums",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"[OK] Intégrité complète de ./vendor/ vérifiée ({len(expected)} fichiers via vendor/SHA256SUMS)")


def copy_lf_text_file(src: str, dst: str) -> None:
    with open(src, "r", encoding="utf-8") as f:
        content = f.read().replace("\r\n", "\n")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def apply_dist_cache_busting() -> None:
    # 1. Versionne d'abord les polices .woff2 dans dist/vendor/fonts/fonts.css
    dist_fonts_dir = os.path.join(DIST_DIR, "vendor", "fonts")
    dist_fonts_css = os.path.join(dist_fonts_dir, "fonts.css")
    with open(dist_fonts_css, "r", encoding="utf-8") as f:
        fonts_css = f.read().replace("\r\n", "\n")

    def repl_font(match: re.Match) -> str:
        rel_woff = match.group(1)[2:]
        woff_path = os.path.join(dist_fonts_dir, rel_woff)
        short_hash = sha256_hex(woff_path)[:10]
        return f"url('{match.group(1)}?v={short_hash}')"

    fonts_css_versioned = FONTS_CSS_URL_RE.sub(repl_font, fonts_css)
    with open(dist_fonts_css, "w", encoding="utf-8", newline="\n") as f:
        f.write(fonts_css_versioned)

    # 2. Versionne ensuite les références ./vendor/* et og-pgva.jpg dans dist/index.html
    dist_index = os.path.join(DIST_DIR, "index.html")
    with open(dist_index, "r", encoding="utf-8") as f:
        html = f.read().replace("\r\n", "\n")

    def repl_vendor(match: re.Match) -> str:
        attr, rel_url = match.group(1), match.group(2)
        rel_fs = os.path.normpath(rel_url[2:])
        asset_path = os.path.join(DIST_DIR, rel_fs)
        short_hash = sha256_hex(asset_path)[:10]
        return f'{attr}="{rel_url}?v={short_hash}"'

    og_short_hash = sha256_hex(os.path.join(DIST_DIR, "og-pgva.jpg"))[:10]
    html_versioned = HTML_VENDOR_ASSET_RE.sub(repl_vendor, html)
    html_versioned = HTML_OG_IMAGE_RE.sub(rf"\1?v={og_short_hash}", html_versioned)

    with open(dist_index, "w", encoding="utf-8", newline="\n") as f:
        f.write(html_versioned)

    # 3. Garde-fou final : vérifie que le hash CSP du <script> inline de dist/index.html
    #    correspond toujours exactement à celui présent dans dist/_headers.
    inline_scripts = re.findall(r"<script>([\s\S]*?)</script>", html_versioned)
    if len(inline_scripts) != 1:
        print(
            f"[ERREUR PACKAGING] Attendu exactement 1 <script> inline dans dist/index.html, trouvé {len(inline_scripts)}",
            file=sys.stderr,
        )
        sys.exit(1)
    js_sri = "sha256-" + base64.b64encode(
        hashlib.sha256(inline_scripts[0].encode("utf-8")).digest()
    ).decode("ascii")
    with open(os.path.join(DIST_DIR, "_headers"), "r", encoding="utf-8") as f:
        dist_headers = f.read()
    if f"'{js_sri}'" not in dist_headers:
        print(
            f"[ERREUR SÉCURITÉ] Désynchronisation CSP entre dist/index.html ('{js_sri}') et dist/_headers !",
            file=sys.stderr,
        )
        sys.exit(1)

    print("[OK] Cache-busting ?v=<sha256> appliqué sur ./dist/ (CSP inline revérifiée)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Vérifie l'intégrité du projet et assemble le dossier de production ./dist/."
    )
    parser.add_argument(
        "--update-vendor-sums",
        action="store_true",
        help="Régénère vendor/SHA256SUMS à partir des fichiers présents dans ./vendor/ puis quitte.",
    )
    args = parser.parse_args()

    if args.update_vendor_sums:
        leaflet_js_path = os.path.join(ROOT, "vendor", "leaflet", "leaflet.js")
        actual_sri = compute_sri_sha256(leaflet_js_path)
        if actual_sri != EXPECTED_LEAFLET_JS_SRI:
            print(
                f"[ERREUR SÉCURITÉ] Refus de régénérer vendor/SHA256SUMS : vendor/leaflet/leaflet.js "
                f"ne correspond pas à Leaflet 1.9.4 officiel ({actual_sri}) !",
                file=sys.stderr,
            )
            sys.exit(1)
        write_vendor_sha256sums()
        return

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

    # 3. Vérification SHA-256 officielle de Leaflet 1.9.4 + manifeste complet vendor/SHA256SUMS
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
    print(f"[OK] Intégrité officielle Leaflet 1.9.4 vérifiée : '{actual_sri}'")
    verify_vendor_sha256sums()

    # 4. Nettoyage et recréation stricte de ./dist/
    if os.path.exists(DIST_DIR):
        shutil.rmtree(DIST_DIR)
    os.makedirs(DIST_DIR, exist_ok=True)

    # Copie normalisée LF pour les fichiers texte critiques, binaire pour les images/polices
    copy_lf_text_file(os.path.join(ROOT, "index.html"), os.path.join(DIST_DIR, "index.html"))
    copy_lf_text_file(os.path.join(ROOT, "_headers"), os.path.join(DIST_DIR, "_headers"))
    shutil.copy2(os.path.join(ROOT, "og-pgva.jpg"), os.path.join(DIST_DIR, "og-pgva.jpg"))

    shutil.copytree(
        os.path.join(ROOT, "vendor"),
        os.path.join(DIST_DIR, "vendor"),
        ignore=shutil.ignore_patterns(
            ".*", "SHA256SUMS", "Thumbs.db", "desktop.ini", "*.bak", "*.log", "*.map"
        ),
    )

    # Normalise aussi en LF les feuilles CSS copiées dans dist/vendor/
    for css_rel in [
        os.path.join("vendor", "tailwind.css"),
        os.path.join("vendor", "leaflet", "leaflet.css"),
        os.path.join("vendor", "fonts", "fonts.css"),
    ]:
        copy_lf_text_file(os.path.join(ROOT, css_rel), os.path.join(DIST_DIR, css_rel))

    # 5. Versionnage automatique ?v=<sha256[:10]> des assets de ./dist/
    apply_dist_cache_busting()

    # 6. Audit final du dossier dist/ généré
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
