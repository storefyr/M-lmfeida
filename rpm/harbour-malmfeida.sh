#!/bin/sh
APK=/usr/share/harbour-malmfeida/Mindustry.apk
PKG=io.anuke.mindustry

if [ "$(id -u)" -eq 0 ] && [ -f "$APK" ]; then
    pkcon install-local -y "$APK" >/dev/null 2>&1 || true
fi

DESKTOP=$(ls /usr/share/applications/apkd_launcher_${PKG}*.desktop 2>/dev/null | head -n 1)
if [ -n "$DESKTOP" ]; then
    exec apkd-launcher "$DESKTOP"
fi
exec apkd-launcher "$PKG"
