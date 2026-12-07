#!/usr/bin/env python3
# Copyright (C) 2026 DPKoss — SPDX-License-Identifier: AGPL-3.0-or-later
"""
Vérifie l'absence de CDN tiers dans index.html, calcule le hash SHA-256 exact
du bloc <script> applicatif inline (fins de ligne LF selon la spécification HTML5),
et génère (ou vérifie avec --check en CI) le fichier _headers pour Cloudflare Pages.

Note HSTS : Strict-Transport-Security est volontairement omis de _headers afin d'être
piloté nativement en périphérie par Cloudflare (SSL/TLS -> Edge Certificates -> HSTS).
"""
import argparse
import base64
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_HTML = os.path.join(ROOT, "index.html")
HEADERS_FILE = os.path.join(ROOT, "_headers")

FORBIDDEN_CDNS = [
    "cdn.tailwindcss.com",
    "unpkg.com",
    "cdn.jsdelivr.net",
    "cdnjs.cloudflare.com",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
]


def build_expected_headers() -> tuple[str, str]:
    if not os.path.isfile(INDEX_HTML):
        print(f"[ERREUR] Fichier introuvable : {INDEX_HTML}", file=sys.stderr)
        sys.exit(1)

    with open(INDEX_HTML, "r", encoding="utf-8") as f:
        html = f.read().replace("\r\n", "\n")

    for cdn in FORBIDDEN_CDNS:
        if cdn in html:
            print(
                f"[ERREUR SÉCURITÉ] Domaine tiers interdit détecté dans index.html : {cdn}",
                file=sys.stderr,
            )
            sys.exit(1)

    if re.search(r'http-equiv=["\']Content-Security-Policy["\']', html, flags=re.IGNORECASE):
        print(
            "[ERREUR SÉCURITÉ] Balise <meta Content-Security-Policy> détectée dans index.html "
            "(bloquerait ./vendor/ en ouverture locale file:// ; la CSP doit rester dans _headers).",
            file=sys.stderr,
        )
        sys.exit(1)

    inline_scripts = re.findall(r"<script>([\s\S]*?)</script>", html)
    if len(inline_scripts) != 1:
        print(
            f"[ERREUR] Attendu exactement 1 bloc <script> inline, trouvé : {len(inline_scripts)}",
            file=sys.stderr,
        )
        sys.exit(1)

    js_bytes = inline_scripts[0].encode("utf-8")
    sha256_b64 = base64.b64encode(hashlib.sha256(js_bytes).digest()).decode("ascii")
    csp_hash = f"sha256-{sha256_b64}"

    csp = (
        "default-src 'none'; "
        f"script-src 'self' '{csp_hash}' https://static.cloudflareinsights.com; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https://tile.openstreetmap.org https://tile.osm.ch "
        "https://a.tile.openstreetmap.fr https://b.tile.openstreetmap.fr https://c.tile.openstreetmap.fr; "
        "font-src 'self'; "
        "connect-src 'self' https://app2.ge.ch https://tile.openstreetmap.org https://cloudflareinsights.com; "
        "manifest-src 'self'; "
        "base-uri 'none'; "
        "form-action 'none'; "
        "object-src 'none'; "
        "frame-ancestors 'none'"
    )

    headers_content = f"""# En-têtes HTTP de sécurité Cloudflare Pages — PGVA.CH
# Généré automatiquement par build/update_csp_hash.py

/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: geolocation=(), camera=(), microphone=(), payment=(), usb=()
  Content-Security-Policy: {csp}

/vendor/leaflet/*
  Cache-Control: public, max-age=31536000, immutable

/vendor/fonts/*
  Cache-Control: public, max-age=31536000, immutable

/vendor/tailwind.css
  Cache-Control: public, max-age=604800, stale-while-revalidate=2592000

/og-pgva.png
  Cache-Control: public, max-age=604800, stale-while-revalidate=2592000
"""
    return csp_hash, headers_content


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Met à jour ou vérifie (--check) le hash CSP SHA-256 de index.html dans _headers."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Vérifie sans écriture que index.html est sans CDN tiers et que _headers est à jour.",
    )
    args = parser.parse_args()

    csp_hash, expected_headers = build_expected_headers()

    if args.check:
        if not os.path.isfile(HEADERS_FILE):
            print(f"[ERREUR CSP] Fichier _headers absent : {HEADERS_FILE}", file=sys.stderr)
            sys.exit(1)

        with open(HEADERS_FILE, "r", encoding="utf-8") as f:
            current_headers = f.read().replace("\r\n", "\n")

        if current_headers != expected_headers:
            print(
                f"[ERREUR CSP] Le fichier _headers n'est pas synchronisé avec le <script> de index.html "
                f"(hash attendu : '{csp_hash}'). Exécutez : python build/update_csp_hash.py",
                file=sys.stderr,
            )
            sys.exit(1)

        print("[OK] Aucun CDN tiers dans index.html")
        print(f"[OK] Mode --check validé : _headers synchronisé ('{csp_hash}')")
        return

    with open(HEADERS_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(expected_headers)

    print("[OK] Aucun CDN tiers dans index.html")
    print(f"[OK] Hash CSP calculé : '{csp_hash}'")
    print(f"[OK] Fichier _headers mis à jour : {HEADERS_FILE}")


if __name__ == "__main__":
    main()
