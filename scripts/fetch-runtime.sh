#!/bin/sh
# Henter kørselstiden til Málmfeida ned i rpm/ (køres af CI før mb2):
#  - stabil Mindustry-release (v160.8): Mindustry.jar + dependencies.jar + assets.jar
#  - OpenJDK 17 JRE (aarch64, Temurin)
#  - arc's SDL.java/SDLGL.java (til gen-sdl-jni.py, som bygger libsdl-arcarm64.so)
#  - native headers (jni.h, SDL2 fra source-tarball, GLES3) til libsdl-arcarm64.so
#  - merge-jars.py + gen-sdl-jni.py (køres i spec'ens %build)
set -eu

TAG="${1:-v160.8}"
OUTDIR="${2:-rpm}"
# arc-submodule svarende til Mindustry v160.8 (gradle.properties: archash)
ARC_HASH="7445105cd2"

mkdir -p "$OUTDIR"

BASE="https://github.com/Anuken/Mindustry/releases/download/${TAG}"
for a in Mindustry.jar dependencies.jar assets.jar; do
    echo "Henter ${a} (${TAG}) ..." >&2
    curl -fL --retry 3 "${BASE}/${a}" -o "$OUTDIR/${a}"
done

echo "Henter OpenJDK 17 JRE (aarch64, Temurin) ..." >&2
curl -fL --retry 3 "https://api.adoptium.net/v3/binary/latest/17/ga/linux/aarch64/jre/hotspot/normal/eclipse" -o "$OUTDIR/openjdk17-jre-aarch64.tar.gz"

echo "Henter arc's SDL.java/SDLGL.java (Arc@${ARC_HASH}) ..." >&2
S="$OUTDIR/.arc-jni-src"
mkdir -p "$S"
for f in SDL.java SDLGL.java; do
    curl -fL --retry 3 "https://raw.githubusercontent.com/Anuken/Arc/${ARC_HASH}/backends/backend-sdl/src/arc/backend/sdl/jni/${f}" -o "$S/${f}"
done
tar -czf "$OUTDIR/arc-jni.tar.gz" -C "$S" SDL.java SDLGL.java
rm -rf "$S"

echo "Pakker native headers (jni.h, SDL2, GLES3) ..." >&2
H="$OUTDIR/.native-headers-src"
mkdir -p "$H/jni" "$H/SDL2" "$H/GLES3" "$H/KHR"
curl -fL --retry 3 "https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.base/share/native/include/jni.h" -o "$H/jni/jni.h"
curl -fL --retry 3 "https://raw.githubusercontent.com/openjdk/jdk17u/master/src/java.base/unix/native/include/jni_md.h" -o "$H/jni/jni_md.h"
T=$(mktemp -d)
curl -fL --retry 3 "https://github.com/libsdl-org/SDL/releases/download/release-2.32.8/SDL2-2.32.8.tar.gz" -o "$T/sdl2.tar.gz"
tar -xzf "$T/sdl2.tar.gz" -C "$T"
cp "$T"/SDL2-2.32.8/include/*.h "$H/SDL2/"
rm -rf "$T"
curl -fL --retry 3 "https://raw.githubusercontent.com/KhronosGroup/OpenGL-Registry/main/api/GLES3/gl3.h" -o "$H/GLES3/gl3.h"
curl -fL --retry 3 "https://raw.githubusercontent.com/KhronosGroup/OpenGL-Registry/main/api/GLES3/gl3platform.h" -o "$H/GLES3/gl3platform.h"
curl -fL --retry 3 "https://raw.githubusercontent.com/KhronosGroup/EGL-Registry/main/api/KHR/khrplatform.h" -o "$H/KHR/khrplatform.h"
tar -czf "$OUTDIR/native-headers.tar.gz" -C "$H" jni SDL2 GLES3 KHR
rm -rf "$H"

# Scripts til %build
cp "$(dirname "$0")/merge-jars.py" "$OUTDIR/merge-jars.py"
cp "$(dirname "$0")/gen-sdl-jni.py" "$OUTDIR/gen-sdl-jni.py"
cp "$(dirname "$0")/patch-cp-str.py" "$OUTDIR/patch-cp-str.py"
cp "$(dirname "$0")/patch-sdl-exit.py" "$OUTDIR/patch-sdl-exit.py"

echo "Færdig: $(ls -la "$OUTDIR")" >&2
