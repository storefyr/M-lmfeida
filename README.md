# Málmfeida

Málmfeida er en afgrening af [Mindustry](https://github.com/Anuken/Mindustry) til Sailfish OS.

Spillet kører **nativt** på Sailfish OS: den officielle desktop-JAR køres på en bundtet
OpenJDK 17 JRE (aarch64) via det SDL3/Wayland/EGL (libhybris), som Mindustry-pakken selv
indeholder. Der bruges **ingen Android App Support (Alien Dalvik)** og **intet fra Google**
(APK'en/JAR'en er verificeret fri for GMS/Firebase/reklamer).

## Repository-struktur

- `rpm/` – Sailfish OS-pakning (`.spec`, desktop-fil, launcher-script, ikon)
- `scripts/fetch-runtime.sh` – henter Mindustry desktop-JAR + OpenJDK 17 JRE (aarch64) før build
- `scripts/install.sh` – én-kommando install/opdatering direkte på telefonen
- `docs/porting-notes.md` – tekniske noter om den native port
- `.github/workflows/` – CI: `build-rpm.yml` bygger RPM på push/PR; `release.yml` publicerer
  GitHub-release ved push af tag `v*`

## Målenhed

**Jolla Phone 2026** – aarch64 (MediaTek Dimensity 7100), Sailfish OS 5.x, ren Wayland (Lipstick)
med EGL/GLES via libhybris. Ingen ekstra krav ud over basis-systemet.

**Rendering (fra Release 37):** Som standard bruges Mesa **llvmpipe** software-GL fra den
medfølgende pakke `malmfeida-softgl` (privat bundt i `/usr/share/harbour-malmfeida/softgl`):
Mali/libhybris-EGL er ustabil på denne enhed (SIGSEGV i `eglCreateWindowSurface`), så spillet
renderes på CPU og præsenteres via wl_shm på Wayland — GPU-driveren læsses aldrig.
`MALMFEIDA_SOFTGL=0` tvinger den gamle shim-sti mod libhybris-GLES. Se `docs/porting-notes.md`.

## Build lokalt

```sh
# Kræver Sailfish SDK (sfdk/mb2). sb2/mb2 har ingen netadgang, så runtime hentes først:
./scripts/fetch-runtime.sh 28069 rpm
sfdk config --push target SailfishOS-latest-aarch64
sfdk build
```

RPM'en lander i `RPMS/`.

## Installation og opdatering på enheden

På Jolla Phone (henter seneste release-RPM og installerer/opdaterer via `pkcon`;
spørger kun om devel-su-adgangskoden). Download først, så scriptet kører med terminalen
på stdin – ellers kan `devel-su` ikke spørge om kodeord:

```sh
curl -fsSL https://raw.githubusercontent.com/storefyr/M-lmfeida/main/scripts/install.sh -o /tmp/malmfeida-install.sh && sh /tmp/malmfeida-install.sh
```

Scriptet ligger i `scripts/install.sh` og virker både ved første installation og ved
opdatering (`pkcon install-local` opgraderer ved nyere version; vælger højeste version blandt
release-assets).

Manuelt alternativ:

```sh
devel-su pkcon install-local harbour-malmfeida-<version>-<release>.aarch64.rpm
```

Derefter startes spillet fra Málmfeida-ikonet i app-rækken. Gemte spil ligger i
`~/.local/share/malmfeida`.

## Udgivelser

Et GitHub-release med RPM bygges automatisk af `.github/workflows/release.yml`, når der pushes
et tag `v*` (f.eks. `git tag v160.8 && git push origin v160.8`). `scripts/install.sh` henter
altid seneste release.

## Licens

GPLv3 – se [LICENSE](LICENSE). Upstream [Anuken/Mindustry](https://github.com/Anuken/Mindustry)
er GPLv3; den bundtede JRE er OpenJDK 17 (GPLv2 med Classpath Exception, via Adoptium Temurin).

## Links

- Upstream: <https://github.com/Anuken/Mindustry>
- Officielle builds (desktop-JAR): <https://github.com/Anuken/MindustryBuilds/releases>
- OpenJDK 17 JRE (Temurin): <https://adoptium.net/>
- Sailfish OS-dokumentation: <https://docs.sailfishos.org/>
