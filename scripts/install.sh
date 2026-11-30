#!/bin/sh
set -eu

REPO="storefyr/M-lmfeida"
BRANCH="main"
API="https://api.github.com/repos/${REPO}/releases/latest"
TMP="${TMPDIR:-/tmp}/harbour-malmfeida-latest.aarch64.rpm"
TMP2="${TMPDIR:-/tmp}/malmfeida-softgl-latest.aarch64.rpm"
SOFTGL_URL=""

# Kodeord til devel-su læses fra /dev/tty, så scriptet også virker via pipe:
#   curl -fsSL https://raw.githubusercontent.com/${REPO}/${BRANCH}/scripts/install.sh | sh -s --
if [ ! -t 0 ] && [ ! -c /dev/tty ]; then
    echo "Bemærk: hverken stdin eller /dev/tty er en terminal – devel-su kan ikke spørge om kodeord." >&2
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

# Valgfrit argument = ønsket release-nr (f.eks. "14" eller "v160.8-14"):
#   sh /tmp/malmfeida-install.sh 14
# Hvis versionen ikke findes på GitHub endnu, prøver scriptet igen hver 12. sekund.
WANT="${1:-}"
if [ -n "$WANT" ]; then
    WANT=$(printf '%s' "$WANT" | sed -E 's/^v//; s/.*-//')
    echo "Ønsker release: -${WANT} (venter indtil den findes; prøver hver 12. sekund)"
fi

echo "Henter seneste release-info for ${REPO} ..."
attempt=0
URL=""
while :; do
    attempt=$((attempt + 1))
    URL=""
    SOFTGL_URL=""
    if JSON=$(fetch "$API"); then
        # Hovedpakken er harbour-malmfeida-*.aarch64.rpm — IKKE softgl-bundtet:
        if [ -n "$WANT" ]; then
            URL=$(printf '%s\n' "$JSON" | grep -oE '"browser_download_url": *"[^"]*harbour-malmfeida-[^"]*aarch64\.rpm"' | sed -E 's/^.*"([^"]*)"$/\1/' | grep -E "[-]${WANT}\.aarch64\.rpm$" | sort -V | tail -n 1)
        else
            URL=$(printf '%s\n' "$JSON" | grep -oE '"browser_download_url": *"[^"]*harbour-malmfeida-[^"]*aarch64\.rpm"' | sed -E 's/^.*"([^"]*)"$/\1/' | sort -V | tail -n 1)
        fi
        # Valgfrit: malmfeida-softgl-bundtet (Mesa llvmpipe software-GL)
        SOFTGL_URL=$(printf '%s\n' "$JSON" | grep -oE '"browser_download_url": *"[^"]*malmfeida-softgl-[^"]*aarch64\.rpm"' | sed -E 's/^.*"([^"]*)"$/\1/' | sort -V | tail -n 1)
    fi
    if [ -n "$URL" ]; then
        break
    fi
    if [ "$attempt" -ge 100 ]; then
        echo "Fejl: kunne ikke finde ${WANT:+release -$WANT }i release efter 100 forsøg (~20 min)." >&2
        exit 1
    fi
    echo "Ikke klar endnu (forsøg ${attempt}) - prøver igen om 12s ..." >&2
    sleep 12
done

echo "Downloader ${URL} ..."
fetch "$URL" "$TMP"
SOFTGL_DL=""
if [ -n "$SOFTGL_URL" ]; then
    echo "Downloader softgl-bundt ${SOFTGL_URL##*/} ..."
    if fetch "$SOFTGL_URL" "$TMP2"; then SOFTGL_DL=1; else echo "Advarsel: softgl-bundt kunne ikke downloades — fortsætter uden (Mali-fallback)." >&2; fi
fi

echo "Nuværende version: $(rpm -q harbour-malmfeida 2>/dev/null || echo 'ikke installeret')"
if [ -n "${SOFTGL_DL:-}" ]; then echo "softgl: $(rpm -q malmfeida-softgl 2>/dev/null || echo 'ikke installeret')"; fi

if ! command -v devel-su >/dev/null 2>&1; then
    echo "Fejl: devel-su findes ikke – aktiver Developer mode (Indstillinger -> Udviklerværktøjer)." >&2
    exit 1
fi

echo "Installerer/opdaterer harbour-malmfeida ..."
do_install() {
    devel-su pkcon install-local -y --allow-untrusted "$TMP" || return 1
    if [ -n "${SOFTGL_DL:-}" ]; then
        devel-su pkcon install-local -y --allow-untrusted "$TMP2" || return 1
    fi
    return 0
}
rc=1
attempt=0
while [ "$attempt" -lt 2 ]; do
    if [ -c /dev/tty ]; then
        if do_install </dev/tty; then
            rc=0
            break
        fi
    else
        if do_install; then
            rc=0
            break
        fi
    fi
    rc=$?
    attempt=$((attempt + 1))
    if [ "$rc" -ne 1 ]; then
        break
    fi
    echo "devel-su fejlede (exit 1) – prøv igen; tast kodeordet når du bliver spurgt." >&2
done
case "$rc" in
    0) echo "Installeret/opdateret." ;;
    5) echo "Allerede installeret i denne version." ;;
    *)
        echo "Fejl (exit $rc). Kontroller at Developer mode er aktiveret og kodeordet sat (Indstillinger -> Udviklerværktøjer)," >&2
        echo "og at scriptet køres direkte i terminalen (ikke via pipe)." >&2
        echo "Manuel fallback: devel-su pkcon install-local -y --allow-untrusted $TMP" >&2
        exit "$rc"
        ;;
esac
if [ -n "${SOFTGL_DL:-}" ] && rpm -q malmfeida-softgl >/dev/null 2>&1; then
    echo "software-GL (llvmpipe) aktiv som standard: $(rpm -q malmfeida-softgl) — Mali/libhybris røres ikke."
fi
echo "Færdig. Start Málmfeida fra app-rækken – kører nativt, uden Android App Support (Alien Dalvik)."
echo "Startlog: ~/.local/share/malmfeida/launch.log – ved problemer kør scripts/diagnose.sh."
