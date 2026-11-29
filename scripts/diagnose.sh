#!/bin/sh
LOG="$HOME/.local/share/malmfeida/launch.log"
RUN=/tmp/malmfeida-run.log

echo "== rpm =="
rpm -q harbour-malmfeida

echo "== kører maks 25s med HYBRIS_DEBUG=1 HYBRIS_TRACE=1 =="
HYBRIS_DEBUG=1 HYBRIS_TRACE=1 timeout 25 /usr/bin/harbour-malmfeida >"$RUN" 2>&1
echo "exit=$?"
echo "== run-log (tail) =="
tail -40 "$RUN"
echo "== hybris/EGL-relaterede linjer =="
grep -i -m30 'wlegl\|gralloc\|wl_buffer\|eglCreate\|eglInitialize\|Fatal' "$RUN"

echo "== seneste hs_err =="
ERR=$(ls -t "$HOME"/hs_err_pid*.log 2>/dev/null | head -n 1)
if [ -n "$ERR" ]; then
    echo "-- $ERR --"
    grep -m1 -A3 'Problematic frame' "$ERR"
    sed -n '/^Native frames/,/^$/p' "$ERR" | head -25
fi

echo "== GL/EGL-libs =="
ls /usr/lib64/libGLES* /usr/lib64/libEGL* /usr/lib64/libhybris/ 2>/dev/null
ls -la /usr/share/harbour-malmfeida/libeglshim.so 2>/dev/null
echo "== launch.log tail =="
tail -20 "$LOG" 2>/dev/null
