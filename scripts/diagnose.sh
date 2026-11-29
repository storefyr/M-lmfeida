#!/bin/sh
# Diagnostik for Málmfeida på enheden (kør som defaultuser i terminalen):
#   curl -fsSL https://raw.githubusercontent.com/storefyr/M-lmfeida/vibe/bootstrap-sailfish-4499d6/scripts/diagnose.sh -o /tmp/diagnose.sh && sh /tmp/diagnose.sh
DIR=/usr/share/harbour-malmfeida
LOG="$HOME/.local/share/malmfeida/launch.log"
RUN=/tmp/malmfeida-run.log

echo "== miljø =="
id
grep -E '^(NAME|VERSION_ID)=' /etc/os-release 2>/dev/null
cat /etc/sailfish-release 2>/dev/null
echo "WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-} XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-} DISPLAY=${DISPLAY:-}"

echo "== pakke =="
rpm -q harbour-malmfeida 2>&1

echo "== installerede filer =="
ls -la "$DIR" 2>&1 | head -20
ls -la "$DIR/jre/bin/java" "$DIR/libeglshim.so" 2>&1
ls -la /usr/share/applications/harbour-malmfeida.desktop /usr/share/icons/hicolor/86x86/apps/harbour-malmfeida.png 2>&1

echo "== sailjail =="
command -v sailjail 2>&1
ps aux 2>/dev/null | grep -i '[s]ailjail' | head -5
ls /usr/share/sailjail/rules/ 2>/dev/null | head -10

echo "== java exec-test (tjekker om sailjail blokerer exec fra /usr/share) =="
"$DIR/jre/bin/java" -version 2>&1
echo "java -version exit=$?"

echo "== kører spillet maks 25s med HYBRIS_DEBUG=1 HYBRIS_TRACE=1 =="
HYBRIS_DEBUG=1 HYBRIS_TRACE=1 timeout 25 /usr/bin/harbour-malmfeida >"$RUN" 2>&1
echo "exit=$?"
echo "-- run-log (tail 50) --"
tail -50 "$RUN"
echo "-- nøglelinjer --"
grep -i -m40 -E 'permission denied|not permitted|sailjail|could not initialize|no such file|egl|sdl|fatal|exception|error' "$RUN" 2>/dev/null

echo "== GL/EGL-libs =="
ls /usr/lib64/libGLES* /usr/lib64/libEGL* /usr/lib64/libhybris/ /usr/lib/libhybris/ 2>/dev/null

echo "== seneste hs_err =="
ERR=$(ls -t "$HOME"/hs_err_pid*.log 2>/dev/null | head -n 1)
if [ -n "$ERR" ]; then
    echo "-- $ERR --"
    grep -m1 -A3 'Problematic frame' "$ERR"
    sed -n '/^Native frames/,/^$/p' "$ERR" | head -25
fi

echo "== launch.log tail =="
tail -30 "$LOG" 2>/dev/null
echo "== færdig =="
