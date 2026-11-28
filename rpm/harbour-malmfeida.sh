#!/bin/sh
DIR=/usr/share/harbour-malmfeida
export MINDUSTRY_DATA_DIR="${HOME}/.local/share/malmfeida"
export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-wayland}"
mkdir -p "$MINDUSTRY_DATA_DIR"
exec "$DIR/jre/bin/java" -jar "$DIR/Mindustry.jar" "$@"
