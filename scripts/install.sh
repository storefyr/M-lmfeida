#!/bin/sh
set -eu

REPO="storefyr/M-lmfeida"
API="https://api.github.com/repos/${REPO}/releases/latest"
TMP="${TMPDIR:-/tmp}/harbour-malmfeida-latest.aarch64.rpm"

fetch() {
    url="$1"
    out="${2:-}"
    if command -v curl >/dev/null 2>&1; then
        if [ -n "$out" ]; then curl -fsSL "$url" -o "$out"; else curl -fsSL "$url"; fi
    elif command -v wget >/dev/null 2>&1; then
        if [ -n "$out" ]; then wget -qO "$out" "$url"; else wget -qO- "$url"; fi
    else
        echo "Fejl: curl eller wget kræves" >&2
        exit 1
    fi
}

echo "Henter seneste release-info for ${REPO} ..."
if ! JSON=$(fetch "$API"); then
    echo "Fejl: kunne ikke hente release-info – findes der et GitHub-release endnu?" >&2
    exit 1
fi
URL=$(printf '%s\n' "$JSON" | grep -oE '"browser_download_url": *"[^"]*aarch64\.rpm"' | head -n 1 | sed -E 's/^.*"([^"]*)"$/\1/')

if [ -z "$URL" ]; then
    echo "Fejl: kunne ikke finde en aarch64-RPM i seneste release" >&2
    exit 1
fi

echo "Downloader ${URL} ..."
fetch "$URL" "$TMP"

echo "Nuværende version: $(rpm -q harbour-malmfeida 2>/dev/null || echo 'ikke installeret')"
echo "Installerer/opdaterer harbour-malmfeida ..."
devel-su pkcon install-local -y --allow-untrusted "$TMP"
echo "Færdig. Start Málmfeida fra app-rækken (kræver Android App Support / Alien Dalvik)."
