#!/bin/sh
# Kompakt Málmfeida-diagnose på enheden. Udskriver KUN det nødvendige (~30 linjer);
# fulde logs ligger i /tmp/malmfeida-run.log og ~/.local/share/malmfeida/launch.log
LOG="$HOME/.local/share/malmfeida/launch.log"
RUN=/tmp/malmfeida-run.log
MARK=/tmp/malmfeida-diag-start
touch "$MARK"

echo "== rpm: $(rpm -q harbour-malmfeida 2>&1) =="

# NB: 'timeout' findes ikke på SFOS - brug background + sleep + kill (busybox-venligt)
HYBRIS_DEBUG=1 HYBRIS_TRACE=1 EGLSHIM_DEBUG=1 GLSHIM_DEBUG=1 /usr/bin/harbour-malmfeida >"$RUN" 2>&1 &
PID=$!
i=0
while [ $i -lt 60 ]; do
    kill -0 "$PID" 2>/dev/null || break
    sleep 1
    i=$((i + 1))
done
if kill -0 "$PID" 2>/dev/null; then echo "== stadig i live efter ${i}s (dræbes nu) =="; else echo "== proces selv afsluttet efter ~${i}s =="; fi
kill "$PID" 2>/dev/null
for p in $(ps | grep '[M]industry.jar' | awk '{print $1}'); do
    kill "$p" 2>/dev/null
done
wait "$PID" 2>/dev/null
echo "== exit=$? =="

echo "== første fejl/resultat-linje =="
grep -m1 -E '\[E\]|SdlError|SIGSEGV|Fatal|Error|Exception|Initialized SDL' "$RUN" 2>/dev/null

echo "== alle arc-fejl/undtagelser i run-log =="
grep -E '\[E\]|Exception|Caused by' "$RUN" 2>/dev/null | head -25

echo "== eglshim (real EGL + bind/choose/context) =="
grep -E '\[eglshim\] (ensure_real|real EGL|eglBindAPI|eglChooseConfig|eglCreateContext)' "$RUN" 2>/dev/null | head -60

echo "== glshim (libGL.so.1 -> GLES) =="
grep -E '\[glshim\]' "$RUN" 2>/dev/null | head -10
ls -la /usr/share/harbour-malmfeida/*.so 2>/dev/null

echo "== alle GL-forsøg fra arc =="
grep -E 'Failed to initialize OpenGL|Initialized SDL' "$RUN" 2>/dev/null | head -20

echo "== GL markører (renderer, GLES, fejl) =="
grep -E 'OpenGL ES|GLES|GL30|No context is current|LWJGL|GLEW|\[GL\]|\[Core\]' "$RUN" 2>/dev/null | head -20

echo "== LWJGL native load-fejl (fuld årsag) =="
grep -B2 -A25 'Failed to load a library' "$RUN" 2>/dev/null | head -40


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

echo "== hs_err (nye siden denne kørsel) =="
_found=0
for ERR in $(find "$HOME" "$HOME/.local/share/malmfeida" -maxdepth 2 -name 'hs_err_pid*.log' -newer "$MARK" 2>/dev/null | sort -u); do
    _found=1
    echo "-- $ERR"
    grep -m1 -A3 'Problematic frame' "$ERR"
    sed -n '/^Native frames/,/^$/p' "$ERR" | head -16
    awk '/^Java frames/{f=1;next} f&&NF==0{exit} f{print}' "$ERR" | head -16
done
[ "$_found" -eq 0 ] && echo "(ingen ny hs_err - intet crash denne kørsel)"

echo "== crash-markører i run-log =="
grep -m3 -E 'SIGSEGV|SIGABRT|Problematic frame|FATAL ERROR|No context is current|Incompatible' "$RUN" 2>/dev/null

echo "== sidste 20 linjer af run-log =="
tail -20 "$RUN" 2>/dev/null

echo "== libwayland-egl =="
_found=0
for f in /usr/lib64/libwayland-egl.so* /usr/lib/libwayland-egl.so*; do
    if [ -e "$f" ]; then echo "$f"; _found=1; fi
done
[ "$_found" -eq 0 ] && echo "ikke fundet"

echo "== fuld log: $RUN og $LOG =="
