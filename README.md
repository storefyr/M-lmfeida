# Málmfeida

Málmfeida er en afgrening af [Mindustry](https://github.com/Anuken/Mindustry) til Sailfish OS.

Mindustry er et tower-defense- og fabriksbyggespil skrevet i Java (libGDX) og udgivet under GPLv3.
På Sailfish OS køres spillet som Android-app via **Android App Support (Alien Dalvik)**. Dette
repository pakker den officielle Android-APK i en RPM, så Málmfeida kan installeres direkte fra
OpenRepos/Chum eller med `pkcon install-local`.

## Repository-struktur

- `rpm/` – Sailfish OS-pakning (`.spec`, desktop-fil, launcher-script, ikon)
- `scripts/fetch-apk.sh` – henter nyeste officielle Mindustry Android-APK fra `Anuken/MindustryBuilds`
- `docs/porting-notes.md` – tekniske noter om porten og åbne punkter
- `.github/workflows/build-rpm.yml` – CI, der bygger RPM-pakker for Sailfish OS

## Målenhed

**Jolla Phone 2026** – aarch64 (MediaTek Dimensity 7100), Sailfish OS 5.x (Android App Support /
Alien Dalvik med Android 13 siden 5.0.0.76). Kun aarch64 er nødvendig; APK'en indeholder
`lib/arm64-v8a` (verificeret for build 28069). Krav: Android App Support installeret og
Jolla-licensen aktiveret.

## Build lokalt

```sh
# Kræver Sailfish SDK (sfdk/mb2). sb2/mb2 har ingen netadgang, så APK'en hentes først:
./scripts/fetch-apk.sh 28069 rpm/Mindustry-BE-Android-28069.apk
sfdk config --push target SailfishOS-latest-aarch64
sfdk build
```

RPM'en lander i `RPMS/`. CI gør det samme via GitHub Actions
(`.github/workflows/build-rpm.yml`, `coderus/sailfishos-platform-sdk-aarch64:5.0.0.43`,
mål `SailfishOS-5.0.0.43-aarch64`).

APK'en hentes med `scripts/fetch-apk.sh` (se `Source0` i `rpm/harbour-malmfeida.spec`):

```sh
./scripts/fetch-apk.sh 28069 rpm/Mindustry-BE-Android-28069.apk   # specifikt build-nummer
./scripts/fetch-apk.sh                                             # nyeste build fra Anuken/MindustryBuilds
```

## Installation og opdatering på enheden

På Jolla Phone (henter seneste release-RPM og installerer/opdaterer via `pkcon`;
spørger kun om devel-su-adgangskoden). Vigtigt: download først, så scriptet kører med
terminal på stdin – ellers kan `devel-su` ikke spørge om kodeord:

```sh
curl -fsSL https://raw.githubusercontent.com/storefyr/M-lmfeida/main/scripts/install.sh -o /tmp/malmfeida-install.sh && sh /tmp/malmfeida-install.sh
```

Scriptet ligger i `scripts/install.sh` og virker både ved første installation og ved opdatering
(`pkcon install-local` opgraderer, hvis den nye RPM har højere version).

Manuelt alternativ:

```sh
devel-su pkcon install-local harbour-malmfeida-<version>-1.aarch64.rpm
```

Ved første start af Málmfeida-ikonet installeres Mindustry-APK'en i Android App Support
(Alien Dalvik) via `apkd-install`, hvorefter spillet startes via `apkd-launcher`.
**Krav:** Android App Support installeret fra Jolla Store (på Jolla Phone 2026 med
Sailfish OS 5.x er det Android 13) og Jolla-licensen aktiveret.

## Udgivelser

Et GitHub-release med RPM bygges automatisk af `.github/workflows/release.yml`, når der pushes
et tag `v*` (f.eks. `git tag v160.8 && git push origin v160.8`). `scripts/install.sh` henter
altid seneste release.

## Licens

GPLv3 – se [LICENSE](LICENSE). Upstream-projektet [Anuken/Mindustry](https://github.com/Anuken/Mindustry)
er ligeledes GPLv3. Den pakkede APK stammer fra
[Anuken/MindustryBuilds](https://github.com/Anuken/MindustryBuilds).

## Links

- Upstream: <https://github.com/Anuken/Mindustry>
- Officielle Android-builds (APK): <https://github.com/Anuken/MindustryBuilds/releases>
- F-Droid-pakke: `io.anuke.mindustry` – <https://f-droid.org/en/packages/io.anuke.mindustry/>
- Sailfish OS-dokumentation: <https://docs.sailfishos.org/>
