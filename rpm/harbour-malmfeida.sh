#!/bin/sh
DIR=/usr/share/harbour-malmfeida
export MINDUSTRY_DATA_DIR="${HOME}/.local/share/malmfeida"
export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-wayland}"
mkdir -p "$MINDUSTRY_DATA_DIR"
LOG="$MINDUSTRY_DATA_DIR/launch.log"
{
    echo "=== $(date) ==="
    echo "WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-} XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-} DISPLAY=${DISPLAY:-}"
    "$DIR/jre/bin/java" -version 2>&1
    "$DIR/jre/bin/java" -Djava.awt.headless=true -jar "$DIR/Mindustry.jar" "$@"
    echo "java exit=$?"
} 2>&1 | tee -a "$LOG"
