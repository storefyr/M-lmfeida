#!/bin/sh
DIR=/usr/share/harbour-malmfeida
export MINDUSTRY_DATA_DIR="${HOME}/.local/share/malmfeida"
export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-wayland}"
export SDL_AUDIODRIVER="${SDL_AUDIODRIVER:-pulseaudio}"
export EGL_PLATFORM="${EGL_PLATFORM:-wayland}"
export HYBRIS_EGLPLATFORM="${HYBRIS_EGLPLATFORM:-wayland}"
export SDL_VIDEO_FORCE_EGL=1
# Bemærk: arc vælger LWJGL GLES-provider (SdlGLESProvider) via et patch af jar'en
# ved bygning (scripts/patch-jar.py) - libhybris/Mali har kun OpenGL ES.
# Dette flag er harmløst og beholdes som ekstra sikkerhed for SDL-niveauet.
export SDL_OPENGL_ES_DRIVER=1
export MINDUSTRY_FORCE_WAYLAND=1
export SDL_EGL_LIBRARY="$DIR/libeglshim.so"
# shim har soname libEGL.so.1, så selv dlopen("libEGL.so.1") rammer shimmen
export LD_PRELOAD="$DIR/libeglshim.so${LD_PRELOAD:+:$LD_PRELOAD}"
GLESLIB=$(ls /usr/lib64/libGLESv2.so.2 /usr/lib/libGLESv2.so.2 2>/dev/null | head -n 1)
if [ -n "$GLESLIB" ]; then
    export SDL_OPENGL_LIBRARY="$GLESLIB"
fi
mkdir -p "$MINDUSTRY_DATA_DIR"
LOG="$MINDUSTRY_DATA_DIR/launch.log"
# Ingen core dumps i hjemmemappen (libhybris' wayland-EGL crasher ved nedlukning)
ulimit -c 0 2>/dev/null
{
    echo "=== $(date) ==="
    echo "WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-} XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-} DISPLAY=${DISPLAY:-} EGL_PLATFORM=${EGL_PLATFORM:-}"
    "$DIR/jre/bin/java" -version 2>&1
    SETSID=$(command -v setsid 2>/dev/null || true)
    if [ -n "$SETSID" ]; then
        # java i egen session: SIGTERM/SIGINT/SIGHUP til launcheren rammer ikke
        # java direkte; trap lukker den hårdt ned (kill -9), så JVM's exit-handlers
        # (og dermed libhybris' ServerWaylandBuffer-dtor) aldrig kører.
        "$SETSID" "$DIR/jre/bin/java" -Djava.awt.headless=true \
            -Dorg.lwjgl.librarypath="$DIR/natives" \
            -XX:ErrorFile="$MINDUSTRY_DATA_DIR/hs_err_pid%p.log" \
            -jar "$DIR/Mindustry.jar" "$@" &
        JPID=$!
        trap 'kill -9 "$JPID" 2>/dev/null' TERM INT HUP
        wait "$JPID"
        echo "java exit=$?"
    else
        "$DIR/jre/bin/java" -Djava.awt.headless=true \
            -Dorg.lwjgl.librarypath="$DIR/natives" \
            -XX:ErrorFile="$MINDUSTRY_DATA_DIR/hs_err_pid%p.log" \
            -jar "$DIR/Mindustry.jar" "$@"
        echo "java exit=$?"
    fi
} 2>&1 | tee -a "$LOG"
