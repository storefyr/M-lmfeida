# Porting-noter – Málmfeida (Mindustry til Sailfish OS)

## Valgt tilgang

Mindustry er skrevet i Java/libGDX og findes ikke som native Sailfish-app. På Sailfish OS køres
Android-apps via **Android App Support (Alien Dalvik)**, hvor `apkd`-tjenesten håndterer
installation, opdatering og afvikling af APK-pakker. Derfor pakker Málmfeida den officielle
Android-APK i en RPM i stedet for at lave en native port.

## Flyde

1. `rpm/harbour-malmfeida.spec` henter APK'en fra `Anuken/MindustryBuilds` (release-assets,
   `Mindustry-BE-Android-<build>.apk`) via `Source0` – ingen binær fil i git.
2. Ved build installeres APK'en i `/usr/share/harbour-malmfeida/Mindustry.apk`, sammen med
   desktop-fil, ikon og launcher (`/usr/bin/harbour-malmfeida`).
3. `%post` i spec'en installerer/opdaterer APK'en i Alien Dalvik via
   `pkcon install-local` (forsinket, så PackageKit-låsen ikke hænger) → `apkd`.
4. Launcheren starter spillet via `apkd-launcher` (Android-apps får en
   `apkd_launcher_<pakke>.desktop` i `/usr/share/applications`).

## Kilder til APK

- Primær: <https://github.com/Anuken/MindustryBuilds/releases> – officielle builds pr. commit
  (f.eks. build `28069` → `Mindustry-BE-Android-28069.apk`). Se `scripts/fetch-apk.sh`.
- Alternativ: F-Droid-pakken `io.anuke.mindustry`
  (`https://f-droid.org/repo/io.anuke.mindustry_<versionCode>.apk`).
- Upstream-kildekode: <https://github.com/Anuken/Mindustry> (tags som `v160.8`).

Versionssynkronisering: spec'ens `Version` følger upstream-tag (`v160.8`), mens
`%define android_build` følger build-nummeret i MindustryBuilds. Begge skal opdateres ved
ny udgivelse – se også `scripts/fetch-apk.sh`.

## Data og gemte spil

Mindustry gemmer kort, schematics og saves i Android-appens data-mappe under Alien Dalvik
(under `/opt/alien/...`). De følger ikke med i RPM-backup af Sailfish – tag backup af
app-data via Android App Supports indstillinger eller filhåndtering.

## Åbne punkter (valideres på enhed)

- Præcis `apkd-launcher`-kald (desktop-fil vs. pakkenavn) på aktuel Sailfish-version.
- Bekræft at `pkcon install-local <apk>` installerer via apkd på mål-versionen.
- Ikonstørrelser ud over 86x86 (hicolor) ved behov.
- Distribution: OpenRepos vs. SailfishOS:Chum (OBS). Navnet følger `harbour-`-konventionen,
  men pakken er tiltænkt community-repositories.
- armv7hl vs. aarch64: APK'en er universal; CI bygger aarch64.
