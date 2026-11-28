# Porting-noter – Málmfeida (Mindustry til Sailfish OS)

## Målmiljø

Jolla Phone 2026 (eneste enhed): MediaTek Dimensity 7100 → **aarch64**, Sailfish OS 5.x
(apparatet leveres med 5.2.11; Android App Support = Android 13 siden Sailfish 5.0.0.76).
Derfor bygges der kun for aarch64. APK'en `Mindustry-BE-Android-28069.apk` (69,8 MB) er
verificeret til at indeholde `lib/arm64-v8a` (plus armeabi-v7a, x86, x86_64).

CI følger samme mønster som `storefyr/Sko-a`: `coderus/sailfishos-platform-sdk-aarch64:5.0.0.43`
med `mb2 -t SailfishOS-5.0.0.43-aarch64 build`.

## Valgt tilgang

Mindustry er skrevet i Java/libGDX og findes ikke som native Sailfish-app. På Sailfish OS køres
Android-apps via **Android App Support (Alien Dalvik)**, hvor `apkd`-tjenesten håndterer
installation, opdatering og afvikling af APK-pakker. Derfor pakker Málmfeida den officielle
Android-APK i en RPM i stedet for at lave en native port.

## Flyde

1. `rpm/harbour-malmfeida.spec` bruger APK'en fra `Anuken/MindustryBuilds`
   (`Mindustry-BE-Android-<build>.apk`) som lokal `Source0` i `rpm/` – ingen binær fil i git
   (`*.apk` er gitignored). sb2/mb2 har ingen netadgang under bygningen, så APK'en hentes først
   med `scripts/fetch-apk.sh` (CI gør det samme). Til OBS/Chum skal der i stedet bruges en
   source service (`download_url`) – se åbne punkter.
2. Ved build installeres APK'en i `/usr/share/harbour-malmfeida/Mindustry.apk`, sammen med
   desktop-fil, ikon og launcher (`/usr/bin/harbour-malmfeida`).
3. Der er ingen auto-install i `%post`: `pkcon install-local` på en APK går IKKE til apkd
   (verificeret – det fejler stille). I stedet installerer launcheren APK'en ved første kørsel
   via `apkd-install <apk>` (køres som defaultuser, hvilket er den korrekte kontekst for apkd).
4. Launcheren finder Android-appens desktop-fil via `X-apkd-packageName=io.anuke.mindustry`
   i `/usr/share/applications/*.desktop` og kører dens `Exec=`-linje. apkd-launcher-syntaks
   (verificeret fra rigtige .desktop-filer på SFOS):
   `apkd-launcher "/data/app/<pkg>-<n>.apk" <pkg>/<activity>` —
   for Mindustry: `io.anuke.mindustry/mindustry.android.AndroidLauncher`
   (fra `android/AndroidManifest.xml` i upstream). Fallback i launcheren bruger denne form.
5. Krav på enheden: Android App Support (Alien Dalvik) installeret fra Jolla Store +
   Jolla-licens aktiveret. Uden det findes `apkd-install`/`apkd-launcher` ikke, og spillet
   kan ikke starte. På Jolla Phone 2026 (SFOS 5.2.x) er App Support = Android 13
   (siden Sailfish 5.0.0.76). Tjek: `rpm -qa | grep -i alien`, `command -v apkd-install`.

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

## Installation/opdatering på enheden

- `scripts/install.sh` kører på telefonen: henter `releases/latest` fra GitHub API, finder
  `browser_download_url` for `*aarch64.rpm`, downloader til `/tmp` og kører
  `devel-su pkcon install-local -y --allow-untrusted <rpm>` (pkcon `-y` = `--noninteractive`;
  `install-local` opgraderer ved nyere version, så samme kommando bruges til update).
  Scriptet skal køres direkte i terminalen (`sh /tmp/...sh`), IKKE via `curl | sh`: devel-su/PAM
  kan ikke spørge om kodeord uden tty og fejler ellers med "Auth failed: Authentication token
  manipulation error". Scriptet advarer hvis stdin ikke er en tty, og ved fejl tjekkes at
  Developer mode + kodeord er sat (Indstillinger -> Udviklerværktøjer). pkcon exit 5 = allerede
  nyeste version.
- Udgivelse: push tag `v*` → `release.yml` bygger RPM (aarch64) og laver GitHub-release via
  `softprops/action-gh-release@v2` (samme mønster som `storefyr/Sko-a`).
- Bemærk: GitHub API uden token har rate limit (60 req/time/IP) – upraktisk ved hånd, fint til
  dette formål.

## Åbne punkter (valideres på enhed)

- `apkd-install` fra launcher som defaultuser: installerer den uden GUI-bekræftelse, og hvor
  lang tid tager det før desktop-filen dukker op (launcher venter op til 20 s).
- Log ved start: `devel-su journalctl -u apkd* --no-pager` hvis spillet går ned lige efter start.
- Hvis BE-buildet (28069) driller, skift til F-Droid-release `io.anuke.mindustry_1116.apk`.
- Ikonstørrelser ud over 86x86 (hicolor) ved behov.
- Distribution: OpenRepos vs. SailfishOS:Chum (OBS). Navnet følger `harbour-`-konventionen,
  men pakken er tiltænkt community-repositories.
- armv7hl/i486: ikke målrettet (kun Jolla Phone 2026 / aarch64); APK'en er universal, så det kan
  tilføjes senere hvis ønsket.
