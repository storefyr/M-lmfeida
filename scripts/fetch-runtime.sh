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

# LWJGL opengles native (linux-arm64): Mindustry desktop-jar'en bundler IKKE
# liblwjgl_opengles.so (kun desktop-GL bruges der), men vores GLES-patch har
# brug for den. Hent den matchende natives-jar fra Maven Central.
LWJGL_VERSION="3.4.3"
NJ="lwjgl-opengles-${LWJGL_VERSION}-natives-linux-arm64.jar"
echo "Henter LWJGL opengles natives (linux-arm64, ${LWJGL_VERSION}) ..." >&2
curl -fL --retry 3 "https://repo1.maven.org/maven2/org/lwjgl/lwjgl-opengles/${LWJGL_VERSION}/${NJ}" -o "$OUTDIR/$NJ"
curl -fL --retry 3 "https://repo1.maven.org/maven2/org/lwjgl/lwjgl-opengles/${LWJGL_VERSION}/${NJ}.sha1" -o "$OUTDIR/$NJ.sha1"
echo "$(cat "$OUTDIR/$NJ.sha1")  $OUTDIR/$NJ" | sha1sum -c -
unzip -p "$OUTDIR/$NJ" "linux/arm64/org/lwjgl/opengles/liblwjgl_opengles.so" > "$OUTDIR/liblwjgl_opengles.so"
rm -f "$OUTDIR/$NJ" "$OUTDIR/$NJ.sha1"

echo "Færdig: $(ls -la "$OUTDIR")" >&2
