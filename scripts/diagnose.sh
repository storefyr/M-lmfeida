#!/bin/sh
# Kompakt Málmfeida-diagnose på enheden. Udskriver KUN det nødvendige (~30 linjer);
# fulde logs ligger i /tmp/malmfeida-run.log og ~/.local/share/malmfeida/launch.log
LOG="$HOME/.local/share/malmfeida/launch.log"
RUN=/tmp/malmfeida-run.log

echo "== rpm: $(rpm -q harbour-malmfeida 2>&1) =="

# NB: 'timeout' findes ikke på SFOS - brug background + sleep + kill (busybox-venligt)
HYBRIS_DEBUG=1 HYBRIS_TRACE=1 EGLSHIM_DEBUG=1 /usr/bin/harbour-malmfeida >"$RUN" 2>&1 &
PID=$!
i=0
while [ $i -lt 25 ]; do
    kill -0 "$PID" 2>/dev/null || break
    sleep 1
    i=$((i + 1))
done
kill "$PID" 2>/dev/null
for p in $(ps | grep '[M]industry.jar' | awk '{print $1}'); do
    kill "$p" 2>/dev/null
done
wait "$PID" 2>/dev/null
echo "== exit=$? =="

echo "== første fejl/resultat-linje =="
grep -m1 -E '\[E\]|SdlError|SIGSEGV|Fatal|Error|Exception|Initialized SDL' "$RUN" 2>/dev/null

echo "== eglshim (real EGL + bind/choose/context) =="
grep -E '\[eglshim\] (ensure_real|real EGL|eglBindAPI|eglChooseConfig|eglCreateContext)' "$RUN" 2>/dev/null | head -60

echo "== alle GL-forsøg fra arc =="
grep -E 'Failed to initialize OpenGL|Initialized SDL' "$RUN" 2>/dev/null | head -20

echo "== GL/LWJGL markører (GLES-patch aktiv? renderer?) =="
grep -E 'OpenGL ES|GLES|GL30|No context is current|LWJGL|\[Core\]' "$RUN" 2>/dev/null | head -20

echo "== LWJGL native load-fejl (fuld årsag) =="
grep -B2 -A25 'Failed to load a library' "$RUN" 2>/dev/null | head -40

echo "== natives i pakken =="
ls -la /usr/share/harbour-malmfeida/natives 2>/dev/null || echo "mappen findes ikke"

echo "== eglMakeCurrent-spor =="
grep '\[eglshim\] eglMakeCurrent' "$RUN" 2>/dev/null | head -10

echo "== eglGetProcAddress-kald via shim (unikke) =="
grep -o 'eglGetProcAddress([^)]*)' "$RUN" 2>/dev/null | sort -u | head -15

echo "== eglGetProcAddress der gav NULL =="
grep -E '\[eglshim\] eglGetProcAddress\(.*\) -> \(nil\)' "$RUN" 2>/dev/null | sort -u | head -20

echo "== vigtige gl-funktioner (resultat) =="
grep -E '\[eglshim\] eglGetProcAddress\((glGetString|glGetIntegerv|glGetError|glViewport|glBindTexture|glGenTextures|glCreateShader|glGenFramebuffers|glClear)\)' "$RUN" 2>/dev/null | head -20

echo "== java/LWJGL-stack ved fatal =="
grep -B2 -A20 -E 'FATAL ERROR|GLEW|ArcRuntimeException|ExceptionInInitializer' "$RUN" 2>/dev/null | head -40

echo "== ordnet spor (LWJGL + eglshim + fatal) =="
grep -n -E 'LWJGL|FATAL|Initialized SDL|\[eglshim\] eglQueryString|\[eglshim\] eglGetProcAddress\(glGetString\)|\[eglshim\] eglMakeCurrent|\[eglshim\] eglCreateContext' "$RUN" 2>/dev/null | head -50

echo "== hybris nøglelinjer =="
grep -i -E 'wlegl|gralloc|fatal|assert|abort|native-egl|hybris-egl|advertise' "$RUN" 2>/dev/null | head -25

echo "== hs_err (kun hvis nyere end denne kørsel) =="
ERR=$(ls -t "$HOME"/hs_err_pid*.log 2>/dev/null | head -n 1)
if [ -n "$ERR" ] && [ ! "$ERR" -nt "$RUN" ]; then
    ERR=""
fi
if [ -n "$ERR" ]; then
    echo "-- $ERR"
    grep -m1 -A1 'Problematic frame' "$ERR"
    sed -n '/^Native frames/,/^$/p' "$ERR" | head -8
else
    echo "(ingen ny hs_err - intet crash denne kørsel)"
fi

echo "== libwayland-egl =="
_found=0
for f in /usr/lib64/libwayland-egl.so* /usr/lib/libwayland-egl.so*; do
    if [ -e "$f" ]; then echo "$f"; _found=1; fi
done
[ "$_found" -eq 0 ] && echo "ikke fundet"

echo "== fuld log: $RUN og $LOG =="
