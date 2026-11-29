#!/bin/sh
set -eu

BUILD="${1:-}"
OUTDIR="${2:-rpm}"

if [ -z "$BUILD" ]; then
    if command -v gh >/dev/null 2>&1; then
        BUILD=$(gh api repos/Anuken/MindustryBuilds/releases/latest --jq '.tag_name')
    else
        BUILD=28069
    fi
fi

mkdir -p "$OUTDIR"

echo "Henter Mindustry desktop-JAR (build ${BUILD}) ..." >&2
curl -fL --retry 3 "https://github.com/Anuken/MindustryBuilds/releases/download/${BUILD}/Mindustry-BE-Desktop-${BUILD}.jar" -o "$OUTDIR/Mindustry-BE-Desktop-${BUILD}.jar"

echo "Henter OpenJDK 17 JRE (aarch64, Temurin) ..." >&2
curl -fL --retry 3 "https://api.adoptium.net/v3/binary/latest/17/ga/linux/aarch64/jre/hotspot/normal/eclipse" -o "$OUTDIR/openjdk17-jre-aarch64.tar.gz"

# Patch-script til jar'en (køres i spec'ens %build)
cp "$(dirname "$0")/patch-jar.py" "$OUTDIR/patch-jar.py"

# NB: liblwjgl_opengles.so (linux-arm64) ligger vendoret i rpm/ (se
# rpm/LWJGL-opengles-NOTICE.txt) - Mindustry desktop-jar bundler den ikke,
# og Maven Central rate-limiter CI, så vi henter den ikke ved build.

echo "Færdig: $(ls -la "$OUTDIR")" >&2
