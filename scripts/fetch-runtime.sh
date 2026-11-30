#!/bin/sh
# Henter kørselstiden til Málmfeida ned i rpm/ (køres af CI før mb2):
#  - stabil Mindustry-release (v160.8): Mindustry.jar + dependencies.jar + assets.jar
#  - OpenJDK 17 JRE (aarch64, Temurin)
#  - merge-jars.py (pakker de tre jar'er sammen i spec'ens %build)
set -eu

TAG="${1:-v160.8}"
OUTDIR="${2:-rpm}"

mkdir -p "$OUTDIR"

BASE="https://github.com/Anuken/Mindustry/releases/download/${TAG}"
for a in Mindustry.jar dependencies.jar assets.jar; do
    echo "Henter ${a} (${TAG}) ..." >&2
    curl -fL --retry 3 "${BASE}/${a}" -o "$OUTDIR/${a}"
done

echo "Henter OpenJDK 17 JRE (aarch64, Temurin) ..." >&2
curl -fL --retry 3 "https://api.adoptium.net/v3/binary/latest/17/ga/linux/aarch64/jre/hotspot/normal/eclipse" -o "$OUTDIR/openjdk17-jre-aarch64.tar.gz"

# Merge-script (køres i spec'ens %build)
cp "$(dirname "$0")/merge-jars.py" "$OUTDIR/merge-jars.py"

echo "Færdig: $(ls -la "$OUTDIR")" >&2
