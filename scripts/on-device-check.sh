#!/bin/sh
# Málmfeida one-shot på Jolla Phone: installer/opdater seneste release-RPM,
# kør fejlfinding (scripts/diagnose.sh) og dump logs.
# Kun devel-su-kodeordet skal tastes manuelt.
#
# One-liner direkte i telefonens terminal (kodeord til devel-su læses fra /dev/tty,
# så det også virker via pipe):
#   curl -fsSL https://raw.githubusercontent.com/storefyr/M-lmfeida/vibe/bootstrap-sailfish-4499d6/scripts/on-device-check.sh | sh -s --
#
# Valgfrit argument = ønsket release-nr (f.eks. "30" eller "v160.8-30"):
#   curl -fsSL https://raw.githubusercontent.com/storefyr/M-lmfeida/vibe/bootstrap-sailfish-4499d6/scripts/on-device-check.sh | sh -s -- 30
# Hvis den version ikke er på GitHub endnu, venter scriptet og prøver igen hver 12. sekund.
set -u

REPO="storefyr/M-lmfeida"
REF="vibe/bootstrap-sailfish-4499d6"
RAW="https://raw.githubusercontent.com/${REPO}/${REF}"
API="https://api.github.com/repos/${REPO}/releases/latest"
TMP="${TMPDIR:-/tmp}/harbour-malmfeida-latest.aarch64.rpm"
LOG="$HOME/.local/share/malmfeida/launch.log"

fetch() {
    url="$1"
    out="${2:-}"
    if command -v curl >/dev/null 2>&1; then
        if [ -n "$out" ]; then curl -fsSL "$url" -o "$out"; else curl -fsSL "$url"; fi
    elif command -v wget >/dev/null 2>&1; then
        if [ -n "$out" ]; then wget -qO "$out" "$url"; else wget -qO- "$url"; fi
    else
        echo "Fejl: curl eller wget kræves" >&2
        return 1
    fi
}

WANT="${1:-}"
if [ -n "$WANT" ]; then
    WANT=$(printf '%s' "$WANT" | sed -E 's/^v//; s/.*-//')
    echo "Ønsker release: -${WANT} (venter indtil den findes; prøver hver 12. sekund)"
fi

echo "[1/5] Henter release-info for ${REPO} ..."
attempt=0
URL=""
while :; do
    attempt=$((attempt + 1))
    URL=""
    if JSON=$(fetch "$API"); then
        if [ -n "$WANT" ]; then
            URL=$(printf '%s\n' "$JSON" | grep -oE '"browser_download_url": *"[^"]*aarch64\.rpm"' | sed -E 's/^.*"([^"]*)"$/\1/' | grep -E "[-]${WANT}\.aarch64\.rpm$" | sort -V | tail -n 1)
        else
            URL=$(printf '%s\n' "$JSON" | grep -oE '"browser_download_url": *"[^"]*aarch64\.rpm"' | sed -E 's/^.*"([^"]*)"$/\1/' | sort -V | tail -n 1)
        fi
    fi
    if [ -n "$URL" ]; then
        break
    fi
    if [ "$attempt" -ge 100 ]; then
        echo "Fejl: fandt ikke ${WANT:+release -$WANT }efter 100 forsøg (~20 min)." >&2
        exit 1
    fi
    echo "Ikke klar endnu (forsøg ${attempt}) - prøver igen om 12s ..."
    sleep 12
done
NAME=${URL##*/}
INSTALLED=$(rpm -q harbour-malmfeida 2>/dev/null || echo 'ikke installeret')
echo "Seneste RPM: ${NAME}"
echo "Installeret nu: ${INSTALLED}"

echo "[2/5] Downloader ${NAME} ..."
if ! fetch "$URL" "$TMP"; then
    echo "Fejl: download fejlede." >&2
    exit 1
fi

if [ "$INSTALLED" = "${NAME%.rpm}" ]; then
    echo "[3/5] Allerede installeret (${INSTALLED}) - springer install over."
else
echo "[3/5] Installerer/opdaterer harbour-malmfeida ..."
if command -v devel-su >/dev/null 2>&1; then
    rc=1
    attempt=0
    while [ "$attempt" -lt 2 ]; do
        # læs kodeord fra terminalen også når scriptet køres via pipe (curl | sh)
        if [ -c /dev/tty ]; then
            if devel-su pkcon install-local -y --allow-untrusted "$TMP" </dev/tty; then
                rc=0
                break
            fi
        else
            if devel-su pkcon install-local -y --allow-untrusted "$TMP"; then
                rc=0
                break
            fi
        fi
        rc=$?
        attempt=$((attempt + 1))
        if [ "$rc" -ne 1 ]; then
            break
        fi
        echo "devel-su fejlede (exit 1) – prøv igen og tast kodeordet." >&2
    done
    case "$rc" in
        0) echo "Installeret/opdateret." ;;
        5) echo "Allerede installeret i denne version – fortsætter." ;;
        *) echo "Advarsel: pkcon exit $rc – fortsætter med diagnostik alligevel." >&2 ;;
    esac
else
    echo "Advarsel: devel-su ikke fundet (Developer mode?). Manuel fallback:" >&2
    echo "  devel-su pkcon install-local -y --allow-untrusted $TMP" >&2
fi
fi

echo
echo "=== KOPIÉR FRA HER (alt indtil næste markør) ==="

echo "[4/5] Kører scripts/diagnose.sh fra ${REF} ..."
# cache-buster så raw.githubusercontent ikke serverer en gammel cached udgave
if fetch "$RAW/scripts/diagnose.sh?ts=$(date +%s)" /tmp/malmfeida-diagnose.sh; then
    sh /tmp/malmfeida-diagnose.sh
else
    echo "Advarsel: kunne ikke hente diagnose.sh - kører launcher direkte 25s:" >&2
    /usr/bin/harbour-malmfeida >/tmp/malmfeida-run.log 2>&1 &
    PID=$!
    i=0
    while [ $i -lt 25 ]; do
        kill -0 "$PID" 2>/dev/null || break
        sleep 1
        i=$((i + 1))
    done
    kill "$PID" 2>/dev/null
    tail -15 /tmp/malmfeida-run.log
fi

echo "[5/5] launch.log tail (fuld log: ${LOG}) ..."
tail -5 "$LOG" 2>/dev/null

echo "=== KOPIÉR TIL HER ==="
