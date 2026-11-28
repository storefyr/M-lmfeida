# Málmfeida

Málmfeida er en afgrening af [Mindustry](https://github.com/Anuken/Mindustry) til Sailfish OS.

Mindustry er et tower-defense- og fabriksbyggespil skrevet i Java (libGDX) og udgivet under GPLv3.
På Sailfish OS køres spillet som Android-app via **Android App Support (Alien Dalvik)**. Dette
repository pakker den officielle Android-APK i en RPM, så Málmfeida kan installeres direkte fra
OpenRepos/Chum eller med `pkcon install-local`.

## Repository-struktur

- `rpm/` – Sailfish OS-pakning (`.spec`, `.yaml`, desktop-fil, launcher-script, ikon)
- `scripts/fetch-apk.sh` – henter nyeste officielle Mindustry Android-APK fra `Anuken/MindustryBuilds`
- `docs/porting-notes.md` – tekniske noter om porten og åbne punkter
- `.github/workflows/build-rpm.yml` – CI, der bygger RPM-pakker for Sailfish OS

## Krav på enheden

- Sailfish OS med **Android App Support (Alien Dalvik)** installeret og Jolla-licensen aktiveret
- armv7hl eller aarch64

## Build lokalt

```sh
# Kræver Sailfish SDK (sfdk/mb2)
sfdk config --push target SailfishOS-latest-aarch64
sfdk build
```

RPM'en lander i `RPMS/`. CI bygger tilsvarende via GitHub Actions
(`.github/workflows/build-rpm.yml`).

APK'en hentes automatisk under bygningen (se `Source0` i `rpm/harbour-malmfeida.spec`). Den kan
også hentes manuelt:

```sh
./scripts/fetch-apk.sh          # nyeste build fra Anuken/MindustryBuilds
./scripts/fetch-apk.sh 28069    # specifikt build-nummer
```

## Installation på enheden

```sh
devel-su pkcon install-local harbour-malmfeida-<version>-1.aarch64.rpm
```

Ved install installeres Mindustry-APK'en i Android App Support (via `apkd`), og spillet får sit
 eget ikon i app-rækken. Alternativt kan APK'en installeres ved at trykke på den i en filhåndtering.

## Licens

GPLv3 – se [LICENSE](LICENSE). Upstream-projektet [Anuken/Mindustry](https://github.com/Anuken/Mindustry)
er ligeledes GPLv3. Den pakkede APK stammer fra
[Anuken/MindustryBuilds](https://github.com/Anuken/MindustryBuilds).

## Links

- Upstream: <https://github.com/Anuken/Mindustry>
- Officielle Android-builds (APK): <https://github.com/Anuken/MindustryBuilds/releases>
- F-Droid-pakke: `io.anuke.mindustry` – <https://f-droid.org/en/packages/io.anuke.mindustry/>
- Sailfish OS-dokumentation: <https://docs.sailfishos.org/>
