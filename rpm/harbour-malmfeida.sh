#!/bin/sh
APK=/usr/share/harbour-malmfeida/Mindustry.apk
PKG=io.anuke.mindustry
COMPONENT="io.anuke.mindustry/mindustry.android.AndroidLauncher"

find_desktop() {
    grep -l "X-apkd-packageName=${PKG}" /usr/share/applications/*.desktop 2>/dev/null | head -n 1
}

DESKTOP=$(find_desktop)

if [ -z "$DESKTOP" ] && [ -f "$APK" ] && command -v apkd-install >/dev/null 2>&1; then
    apkd-install "$APK" >/dev/null 2>&1 || true
    i=0
    while [ "$i" -lt 20 ]; do
        DESKTOP=$(find_desktop)
        [ -n "$DESKTOP" ] && break
        sleep 1
        i=$((i + 1))
    done
fi

if [ -n "$DESKTOP" ]; then
    EXECLINE=$(grep '^Exec=' "$DESKTOP" | head -n 1 | sed 's/^Exec=//')
    if [ -n "$EXECLINE" ]; then
        exec sh -c "$EXECLINE"
    fi
fi

if command -v apkd-launcher >/dev/null 2>&1; then
    APKFILE=$(ls /data/app/${PKG}-*.apk 2>/dev/null | head -n 1)
    if [ -n "$APKFILE" ]; then
        exec apkd-launcher "$APKFILE" "$COMPONENT"
    fi
    exec apkd-launcher "$PKG"
fi

if command -v notify-send >/dev/null 2>&1; then
    notify-send "Málmfeida" "Android App Support (Alien Dalvik) mangler, eller APK'en kunne ikke installeres."
fi
echo "Málmfeida: apkd-launcher/apkd-install findes ikke - installer Android App Support fra Jolla Store." >&2
exit 1
