#!/bin/sh
set -eu

REPO="storefyr/M-lmfeida"
BRANCH="main"
API="https://api.github.com/repos/${REPO}/releases/latest"
TMP="${TMPDIR:-/tmp}/harbour-malmfeida-latest.aarch64.rpm"

if [ ! -t 0 ]; then
    echo "Bemærk: stdin er ikke en terminal – devel-su kan ikke spørge om kodeord via pipe." >&2
    echo "Download og kør i stedet direkte i terminalen:" >&2
    echo "  curl -fsSL https://raw.githubusercontent.com/${REPO}/${BRANCH}/scripts/install.sh -o /tmp/malmfeida-install.sh && sh /tmp/malmfeida-install.sh" >&2
fi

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
URL=$(printf '%s\n' "$JSON" | grep -oE '"browser_download_url": *"[^"]*aarch64\.rpm"' | sed -E 's/^.*"([^"]*)"$/\1/' | sort -V | tail -n 1)

if [ -z "$URL" ]; then
    echo "Fejl: kunne ikke finde en aarch64-RPM i seneste release" >&2
    exit 1
fi

echo "Downloader ${URL} ..."
fetch "$URL" "$TMP"

echo "Nuværende version: $(rpm -q harbour-malmfeida 2>/dev/null || echo 'ikke installeret')"

if ! command -v devel-su >/dev/null 2>&1; then
    echo "Fejl: devel-su findes ikke – aktiver Developer mode (Indstillinger -> Udviklerværktøjer)." >&2
    exit 1
fi

echo "Installerer/opdaterer harbour-malmfeida ..."
rc=0
devel-su pkcon install-local -y --allow-untrusted "$TMP" || rc=$?
case "$rc" in
    0) echo "Installeret/opdateret." ;;
    5) echo "Allerede installeret i denne version." ;;
    *)
        echo "Fejl (exit $rc). Kontroller at Developer mode er aktiveret og kodeordet sat (Indstillinger -> Udviklerværktøjer)," >&2
        echo "og at scriptet køres direkte i terminalen (ikke via pipe). RPM ligger stadig i $TMP" >&2
        exit "$rc"
        ;;
esac
echo "Færdig. Start Málmfeida fra app-rækken (kræver Android App Support / Alien Dalvik)."
