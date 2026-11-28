#!/bin/sh
set -eu

BUILD="${1:-}"
OUT="${2:-}"

if [ -z "$BUILD" ]; then
    if command -v gh >/dev/null 2>&1; then
        BUILD=$(gh api repos/Anuken/MindustryBuilds/releases/latest --jq '.tag_name')
    else
        BUILD=28069
    fi
fi

APK="Mindustry-BE-Android-${BUILD}.apk"
URL="https://github.com/Anuken/MindustryBuilds/releases/download/${BUILD}/${APK}"
OUT="${OUT:-${APK}}"

echo "Henter ${URL}" >&2
curl -fL --retry 3 "$URL" -o "$OUT"
echo "Gemte ${OUT}" >&2
