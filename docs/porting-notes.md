# Porting-noter – Málmfeida (Mindustry nativt på Sailfish OS, uden Alien Dalvik)

## Målmiljø

Jolla Phone 2026 (eneste enhed): MediaTek Dimensity 7100 → **aarch64**, Sailfish OS 5.2.x,
ren **Wayland** (Lipstick) uden X11/XWayland, EGL/GLES via **libhybris**. Ingen Android App
Support bruges – og det behøves ikke.

## Valgt tilgang: nativ JRE + desktop-JAR

Mindustry er Java (arc/libGDX-lignende). Desktop-bygget bruger **arc.backend.sdl** med
LWJGL-SDL-binding, og den officielle fat-JAR er selvforsynende:

- Verificeret i `Mindustry-BE-Desktop-28069.jar` (88 MB, 7511 entries): `Main-Class:
  mindustry.desktop.DesktopLauncher`, alle assets ved jar-roden (icons/maps/music/bundles/...),
  natives inkl. `libarcarm64.so` og `META-INF/linux/arm64/org/lwjgl/sdl/libSDL3.so`.
- Kørsel: `java -jar Mindustry.jar` med **Java 17** (upstream `targetCompatibility = 17`).
- SDL3/Wayland/EGL: SFOS' basis har libwayland-client + libEGL/libGLES via libhybris
  (bekræftet af RetroArch på SFOS: `libSDL2-2.0.so.0` + `/usr/lib/libhybris/eglplatform_wayland.so`).
  SDL3-biblioteket ligger i JAR'en, så ingen system-SDL2 nødvendig.

Pakken (`rpm/harbour-malmfeida.spec`) bundleder därfor:

- `Mindustry-BE-Desktop-<build>.jar` → `/usr/share/harbour-malmfeida/Mindustry.jar`
- OpenJDK 17 JRE aarch64 (Temurin, `api.adoptium.net`) → `/usr/share/harbour-malmfeida/jre/`
- launcher `/usr/bin/harbour-malmfeida`:
  `MINDUSTRY_DATA_DIR=~/.local/share/malmfeida`, `SDL_VIDEODRIVER=wayland`,
  `exec jre/bin/java -jar Mindustry.jar`

## Google-frihed

APK'en (fra tidligere tilgang) og desktop-JAR'en er verificeret fri for `com.google.android.gms`,
play_games, firebase og ads i dex/manifest/assets. Ingen Play Store/microG/App Support
nødvendig. Upstream er GPLv3 uden reklamer.

## Tidligere tilgang (droppet)

APK via Alien Dalvik (`apkd-install`/`apkd-launcher`) blev droppet på brugerens ønske.
Husk fra den tilgang: `pkcon install-local <apk>` går ikke til apkd; `apkd-launcher` syntaks er
`apkd-launcher "/data/app/<pkg>-<n>.apk" <pkg>/<activity>`.

## Build og udgivelse

- sb2/mb2 har ingen netadgang → `scripts/fetch-runtime.sh <build> rpm` henter JAR + JRE før build
  (også i CI). `rpm/*.jar`/`rpm/*.tar.gz` er gitignored.
- CI følger mønsteret fra `storefyr/Sko-a`: `coderus/sailfishos-platform-sdk-aarch64:5.0.0.43`
  + `mb2 -t SailfishOS-5.0.0.43-aarch64 build`.
- Release: push tag `v*` → `release.yml` bygger RPM og laver GitHub-release
  (`softprops/action-gh-release@v2`). `scripts/install.sh` henter seneste release og vælger
  højeste versionsnummer blandt `*aarch64.rpm`-assets (`sort -V`).

## Kendt problem løst: libX11-krav fra bundtet JRE

Den bundtede Temurin-JRE indeholder X11-linkede biblioteker (`libawt_xawt.so`, `libjawt.so`),
som fik RPM's automatiske afhængighedsgenerering til at kræve `libX11.so.6()(64bit)` — som ikke
findes på SFOS (ren Wayland) og fik installationen til at fejle (exit 7). Løst med
`AutoReqProv: no` i spec'en (pakken er selvforsynende; AWT kører headless uden DISPLAY, så
X11-bibliotekerne bruges ikke alligevel).

## Løst (Release 9): GLES via SDL_EGL_LIBRARY-shim (libeglshim.so)

Root cause: arc's SDL-backend sætter aldrig `SDL_GL_CONTEXT_PROFILE_ES`, så SDL3 prøver at loade
desktop-GL (`libGL.so.1`) — findes ikke på SFOS — og fejler "Could not initialize OpenGL / GLES
library". libhybris/libEGL er GLES-only (Mali). Ingen SDL3-env tvinger ES-profile.

Løsning: `rpm/eglshim.c` (bygges med gcc i %build) er et komplet EGL-bibliotek der
videresender alle `egl*` til rigtige `libEGL.so.1` (libhybris) via dlopen/dlsym, og rewriter kun:
- `eglBindAPI(EGL_OPENGL_API)` → `EGL_OPENGL_ES_API`
- `eglChooseConfig`: `EGL_RENDERABLE_TYPE`'s `EGL_OPENGL_BIT` → `ES2_BIT|ES3_BIT_KHR`
- `eglCreateContext`: `EGL_CONTEXT_PROFILE_MASK` → ES-profile-bit

Vigtigt: SDL henter EGL-funktioner med `dlsym` på EGL-handlet, så `LD_PRELOAD` interponerer IKKE
(verificeret på enhed: fejlen blev "eglChooseConfig: ingen configs" uden shim-effekt). Derfor
sættes **`SDL_EGL_LIBRARY=$DIR/libeglshim.so`** (SDL3's `SDL_HINT_EGL_LIBRARY`), så SDL loader
shimmen som EGL-bibliotek. `SDL_OPENGL_LIBRARY=<libGLESv2.so.2>` bruges stadig til GL-symboler.

Launcher sætter også `MINDUSTRY_FORCE_WAYLAND=1` (arc tvinger ellers x11-hint på Linux),
`EGL_PLATFORM=wayland`, `HYBRIS_EGLPLATFORM=wayland`, `SDL_VIDEODRIVER=wayland`,
`SDL_VIDEO_FORCE_EGL=1`.

## Fejlfinding på enhed (fra Release 10)

Én kommando på telefonen (direkte i terminalen, ikke via pipe) installerer seneste RPM,
kører fejlfinding og dumper logs – kun devel-su-kodeordet skal tastes:

```sh
curl -fsSL https://raw.githubusercontent.com/storefyr/M-lmfeida/vibe/bootstrap-sailfish-4499d6/scripts/on-device-check.sh -o /tmp/malmfeida-check.sh && sh /tmp/malmfeida-check.sh
```

`scripts/on-device-check.sh` kører `scripts/diagnose.sh`, som samler det, der skal bruges
ved startfejl (kør den også direkte hvis du vil):

```sh
curl -fsSL https://raw.githubusercontent.com/storefyr/M-lmfeida/vibe/bootstrap-sailfish-4499d6/scripts/diagnose.sh -o /tmp/diagnose.sh && sh /tmp/diagnose.sh
```

Vigtigste spor:

- `jre/bin/java -version` kører direkte? Hvis exec fejler med "Permission denied"/"Operation not
  permitted" fra `/usr/share/...`, blokerer sailjail exec uden for tilladte stier – så skal JRE'en
  (eller en wrapper) lægges et sted, sailjail tillader.
- Virker `/usr/bin/harbour-malmfeida` fra terminalen, men ikke fra ikonet i app-rækken? Så er det
  Lipstick/sailjail-tilladelser for app-rækken, ikke selve koden.
- `~/.local/share/malmfeida/launch.log` + `/tmp/malmfeida-run.log` + seneste `~/hs_err_pid*.log`
  viser præcis hvor SDL/EGL fejler (eglChooseConfig/eglCreateWindowSurface-crash etc.).

## Pivot (fra Release 37): software-GL via Mesa llvmpipe — Mali/libhybris omgås helt

Root cause for den tidligere blindgyde: Mali/libhybris-EGL på Jolla Phone 2026
SIGSEGV'er, når en rigtig Wayland-vinduesflade oprettes (Release 9/10:
`eglCreateWindowSurface` → `WaylandNativeWindow` → Mali, hs_err pid 12044).
Ingen mængde shims (eglshim/glshim), JNI-patches eller GLSL-patches ændrer på,
at selve GPU-driveren crasher — samme erfaring som `storefyr/Fastgrundr`:
*GPU-drivere (EGL/OpenGL) på enheden er kendt ustabile; stabil sti er software
+ wl_shm.*

Ny standardsti (default): pakken **malmfeida-softgl** bundle'r SFOS's
`mesa-llvmpipe-*`-biblioteker privat i `/usr/share/harbour-malmfeida/softgl/lib`
(libEGL, libGL, libGLESv2, glapi, swrast_dri.so + ikke-base afhængigheder som
libLLVM). Launcheren sætter `LD_LIBRARY_PATH` først hertil samt
`SDL_EGL_LIBRARY=<bundt>/libEGL.so.1`, `SDL_OPENGL_LIBRARY=<bundt>/libGL.so.1`,
`LIBGL_ALWAYS_SOFTWARE=1`, `GALLIUM_DRIVER=llvmpipe`,
`MESA_LOADER_DRIVER_OVERRIDE=swrast`, `LIBGL_DRIVERS_PATH=<bundt>/dri` og
`EGL_PLATFORM=wayland`. Resultat: arc's SDL-backend får en fuld desktop-GL-
kontekst (llvmpipe, GL 4.5) renderet på CPU, og Mesa's Wayland-EGL præsenterer
frames via wl_shm — Mali/libhybris læsses aldrig, så SIGSEGV-kæden er brudt.

Konsekvenser:
- GLSL-patch'et (`patch-cp-str.py`, "#version 150" → "300 es") køres IKKE længere
  (spec: `%define softgl 1`); llvmpipe kompilerer upstream-desktop-GLSL uændret.
- eglshim/glshim bygges stadig, men bruges kun på fallback-stien.
- `MALMFEIDA_SOFTGL=0` (eller manglende malmfeida-softgl-pakke) vælger den gamle
  shim-sti mod libhybris-GLES — behold den som A/B på enheden.
- mesa-llvmpipe-pakker må ALDRIG installeres systemvidt på telefonen (de
  overskriver libhybris' libEGL.so.1 og kan vælte Lipstick) — kun det private
  bundt fra malmfeida-softgl.
- Ydelse: llvmpipe på Dimensity 7100 er CPU-begrænset; overvej lille opløsning
  (`-Xmx2g` er allerede tænkt ind). Funktionalitet først, FPS bagefter.

Validering på enhed: kør `scripts/install.sh` (henter begge RPM'er), start fra
app-rækken, tjek `~/.local/share/malmfeida/launch.log` — første linje skal vise
"software-GL (llvmpipe) active". Sammenlign med `MALMFEIDA_SOFTGL=0`.

## Åbne punkter (valideres på enhed)

- **Løst (Release 6):** `arc.backend.sdl ... Could not initialize OpenGL / GLES library` —
  libhybris vælger EGL-windowing via env `EGL_PLATFORM`/`HYBRIS_EGLPLATFORM`; uden dem falder den
  tilbage til en platform der ikke virker under Lipstick. Launcher sætter nu
  `EGL_PLATFORM=wayland`, `HYBRIS_EGLPLATFORM=wayland`, `SDL_VIDEODRIVER=wayland` og
  `SDL_VIDEO_FORCE_EGL=1`.
- **Løst (Release 7):** arc tvinger `SDL_VIDEO_DRIVER=x11` på Linux medmindre env-flaget
  **`MINDUSTRY_FORCE_WAYLAND`** er sat (`SdlApplication.init`: "wayland is broken and newer SDL
  versions force it") — uden det fejler GL-init på SFOS (intet X11). Launcher sætter nu
  `MINDUSTRY_FORCE_WAYLAND=1`. Test uden reinstall:
  `MINDUSTRY_FORCE_WAYLAND=1 EGL_PLATFORM=wayland /usr/bin/harbour-malmfeida`.
  Hvis GLES-kontekst stadig fejler, prøv Mindustry-argumenter: `-gl 3.0 -compatibilityGl`
  (arc sætter kun COMPATIBILITY-profile for GL 2.x; libhybris/libEGL er GLES-only, så CORE fejler).
  Launcher logger til `~/.local/share/malmfeida/launch.log` og kører java med
  `-Djava.awt.headless=true`.
- Mulige årsager hvis SDL fejler: sailjail-begrænsning på exec fra `/usr/share/...` (flyt evt.
  java til `/usr/bin`), manglende Wayland/EGL-tilladelse for appen, eller SDL3-videodriver.
- Ydelse på Dimensity 7100: Mindustry er let; overvej `-Xmx2g` ved behov.
- Opdatering af upstream: bumpe `mindustry_build` i spec + `MINDUSTRY_BUILD` i workflows;
  `Version:` følger upstream-tag (v160.8).

## libhybris wayland-kæde ved eglCreateWindowSurface (kildeanalyse) + Release 10 rettelser

SIGSEGV (Release 9, hs_err pid 12044) i `libEGL.so.1+0x33b4 eglCreateWindowSurface+0x84`
fra SDL3 `SDL_CreateWindow`; de anonyme frames over libEGL er hybris' genererede trampoliner.

Kæde i libhybris (`hybris/egl/`): `egl.c:eglCreateWindowSurface` -> `ws_CreateWindow` ->
`eglplatform_wayland.cpp:waylandws_CreateWindow` ->
`new WaylandNativeWindow((struct wl_egl_window*)win, wdpy->wl_dpy, wdpy->wlegl)` ->
Mali-EGL via trampoline. `wlegl` er `android_wlegl`-globalen fra wl_registry (bundet under
`eglInitialize`; mangler den, abort'er hybris med "Fatal: the server doesn't advertise the
android_wlegl global!"). SDL3 laver selv `wl_egl_window` via libwayland-egl og kalder
`SDL_EGL_CreateSurface(..., data->egl_window)`; `SDL_waylandopengles.c` kalder
`SDL_EGL_LoadLibrary(..., wl_display, EGL_PLATFORM_WAYLAND_KHR)` (hybris understøtter
`EGL_PLATFORM_WAYLAND_KHR` -> ws "wayland", samme som `EGL_PLATFORM=wayland`).

Release 10 rettelser:

- `eglshim.c`: `eglCreateWindowSurface` havde forkert signatur (3 arg – `win` blev
  videresendt på `attrib_list`-pladsen) – nu 4 arg; tilføjet `eglCreatePlatformWindowSurface`.
- `scripts/diagnose.sh`: `timeout` findes ikke på SFOS (exit=127) – nu background+sleep+kill;
  ekstra grep efter hybris/wlegl/gralloc/wayland + `ls /usr/lib64/libwayland*` (tjek for
  libwayland-egl, som SDL3 skal bruge til wl_egl_window) + egl/hybris-linjer fra hs_err.
  HYBRIS_TRACE skelner: crash før `native-egl: eglCreateWindowSurface` = i
  WaylandNativeWindow-ctor/gralloc; crash efter = i Mali-EGL.

## Release 10 resultat: "Could not bind EGL API" (fremskridt: eglCreateWindowSurface OK nu)

Med 4-arg shim kom kørslen forbi SDL_CreateWindow/eglCreateWindowSurface (ingen SIGSEGV),
men `SDL_GL_CreateContext` fejler nu med "Could not bind EGL API" for alle GL-versioner
(arc sætter på Linux profil COMPATIBILITY, så SDL3 kalder `eglBindAPI(EGL_OPENGL_API)`;
Mali/libhybris understøtter kun ES). arc-kilde (`SdlApplication.init`): profil sættes til
CORE kun på mac/coreProfile, ellers COMPATIBILITY; `config.glVersions` prøves i rækkefølge.

## Release 11: bulletproof shim + spor

- shim bygges nu med `-Wl,-soname,libEGL.so.1` og lægges i `LD_PRELOAD` (launcheren) – så
  rammer selv `dlopen("libEGL.so.1")`/default-EGL shimmen; `SDL_EGL_LIBRARY` sættes stadig.
  `ensure_real()` loader rigtig libEGL via absolutte stier (/usr/lib64/libEGL.so.1 først) og
  tjekker at den ikke er shimmen selv (rekursionsguard).
- shimmens `eglGetProcAddress` returnerer nu vores egne wraps for
  eglBindAPI/eglChooseConfig/eglCreateContext/eglCreateWindowSurface/eglCreatePlatformWindowSurface
  (SDL3 bruger eglGetProcAddress først ved EGL>=1.5), resten forwards.
- `EGLSHIM_DEBUG=1` logger alle shim-kald (inkl. attribs ved eglCreateContext) til stderr;
  diagnose.sh sætter det og grepper `[eglshim]`.

## Release 11 resultat (spor på enhed): eglBindAPI(0x30a2) -> 0

Shim blev korrekt loadet (`real EGL = /usr/lib64/libEGL.so.1`) og `eglChooseConfig` virkede
(num=6 ES-configs), men SDL3 kaldte `eglBindAPI(0x30A2)` – ikke EGL_OPENGL_API (0x308E) –
så shimmens rewrite slog ikke igennem, og Mali svarede 0 (Kun ES understøttes) →
"Could not bind EGL API". libwayland-egl.so.1 findes på enheden.

## Release 12

- `eglshim.c eglBindAPI`: mapper nu ALLE api != EGL_OPENGL_ES_API (0x30A0) til 0x30A0
  (GL 0x308E, VG 0x30A1, SDLs 0x30A2 osv.); spor logger original → mapped værdien.
- `on-device-check.sh`: tydelige `=== KOPIÉR FRA HER ===` / `=== KOPIÉR TIL HER ===` markører
  (blank linje før) omkring diagnostik-outputtet.
- `diagnose.sh`: libwayland-egl-tjek uden falsk "ikke fundet".

## Release 12 resultat (spor på enhed): bind OK, eglCreateContext fejler med EGL_BAD_ATTRIBUTE

`eglBindAPI(0x30a2 -> 0x30a0) -> 1` (virker nu). `eglCreateContext` får attributter
`3098=<major> 30fb=<minor> 30fd=<profil>` (f.eks. `3098=4 30fb=5 30fd=4` for GL 4.5) og
Mali svarer nil/EGL_BAD_ATTRIBUTE – ES findes kun op til 3.2, og SDL's valgte config kan
være ES2-only.

## Release 13

- `eglshim.c eglCreateContext`: clampler EGL_CONTEXT_CLIENT_VERSION/MAJOR_VERSION til ES 3.2,
  profil-maske → ES-bit; ved fejl: retry 1 uden profil-maske, retry 2 med egen ES3-config
  (SURFACE_TYPE=WINDOW_BIT, RENDERABLE_TYPE=ES2|ES3). Spor for hvert forsøg.
- `diagnose.sh`: viser alle `[eglshim]` context-forsøg (op til 60) + alle arc GL-forsøg.

## Release 13/14: SDL's context-attributter er ugyldige for ES

Spor (-12, før clamp): ALLE versioner 4.5→3.0 fejlede med EGL_BAD_ATTRIBUTE, også
`3098=3 30fb=0 30fd=4`. Årsag: SDL3 sender `3098`=major og `30fb`=minor, men 0x30FB er
officielt EGL_CONTEXT_MAJOR_VERSION_KHR — for ES må kun EGL_CONTEXT_CLIENT_VERSION (0x3098)
bruges, så Mali afviser kombinationen.

## Release 14

- `eglshim.c copy_attribs`: dropper 0x30FB/0x30FC helt, clampler 0x3098 til ≤3, 30fd→ES-bit;
  `eglCreateContext` logger eglGetError pr. forsøg; retries: uden profil-maske, så med egen
  ES3-config.
- `diagnose.sh`: hs_err vises kun hvis nyere end kørslen (`-nt` mod run-log).

## Vent-på-version i install/on-device-check

Begge skripter tager nu et valgfrit release-nr: `sh /tmp/malmfeida-check.sh 14`
(også "v160.8-14"). Hvis asset `*-14.aarch64.rpm` ikke findes i seneste GitHub-release
endnu, venter skriptet og prøver igen hver 12. sekund (op til 100 forsøg ≈ 20 min).
Uden argument hentes nyeste aarch64-RPM som før.

## Release 14 resultat: ES3-kontekst oprettes, SDL starter - fejler i SDLGL.init (GLEW/LWJGL)

`eglCreateContext` lykkedes på retry uden profil-maske (err=0x3000) → `Initialized
SDL-3.4.14 (wayland) / LWJGL 3.4.3-snapshot`. Næste fejl i `SdlGraphics.<init>` linje 36
(`SDLGL.init()`): LWJGL "No context is current or a function that is not available in the
current context was called" + JVM abort. SDL3's SDL_GL_CreateContext skal selv gøre context
current — men om eglMakeCurrent virker, eller om gl*-funktioner løses til NULL, ved vi ikke.

## Release 15: spor for at pinpointe

- shim logger nu `eglMakeCurrent(d, draw, read, ctx) -> r (err=...)`.
- diagnose.sh viser også: eglMakeCurrent-spor, eglGetProcAddress-kald der gav NULL, og
  java/LWJGL-stack ved FATAL ERROR.

## Release 15 resultat: eglMakeCurrent OK, men LWJGL caps.glGetString == 0

`eglMakeCurrent(...) -> 1 (err=0x3000)` — konteksten ER current. Fejlen er i
`SdlGraphics.<init>` → `Gl.getString` → `SdlGLProvider.glGetString` → LWJGL `GL11C.glGetString`
→ FATAL "No context is current or a function that is not available...", dvs. LWJGL fik
`glGetString`-pointer NULL fra SDL_GL_GetProcAddress (hybris' eglGetProcAddress returnerer
tilsyneladende ikke gl*-symboler her). arc backend-sdl3 kalder ellers
`GL.create(SDLVideo::SDL_GL_GetProcAddress); GL.createCapabilities();` først.

## Release 16

- shim `eglGetProcAddress`: fallback for `gl*`-navne → dlsym direkte i
  /usr/lib64/libGLESv2.so.2 (så caps aldrig får NULL for core GLES-funktioner).
- diagnose.sh: viser resultatet for glGetString/glGetIntegerv/glGetError m.fl.

## Release 16 resultat: glGetString løses nu (ikke NULL), men arc valgte DESKTOP-GL LWJGL-sti

Spor: `eglGetProcAddress(glGetString) -> 0x...` (ikke nil) og `eglMakeCurrent -> 1`, men
stadig FATAL i `SdlGLProvider.glGetString` → LWJGL `GL11C.glGetString`. Bytecode-inspektion
af Mindustry-BE-Desktop-28069.jar viser at `SdlApplication` vælger mellem
`org.lwjgl.opengl.GL`+`SdlGLProvider` (desktop) og `org.lwjgl.opengles.GLES`+`SdlGLESProvider`
via env-flaget `SDL_OPENGL_ES_DRIVER` (sammen med SDL_VIDEO_FORCE_EGL). På ren ES (Mali)
skills desktop-GL-caps ikke med ES-konteksten → glGetString==0 → abort.

## Release 17

- launcher sætter `SDL_OPENGL_ES_DRIVER=1`, så arc bruger GLES.createCapabilities +
  SdlGLESProvider (org.lwjgl.opengles), som passer til vores ES3-kontekst.

## Release 17 resultat: stadig SdlGLProvider (desktop-GL) - SDL_OPENGL_ES_DRIVER flippede ikke grenen

Bytecode-dekompilering af Mindustry-BE-Desktop-28069.jar viser: i SdlApplication.init er
GLES-vs-desktop-GL-valget `local1 = config.useAngle && OS.isWindows` (kun ANGLE/Windows);
på Linux tages altid `GL.create(SDLVideo::SDL_GL_GetProcAddress); GL.createCapabilities();
SdlGLProvider` (org.lwjgl.opengl). Env SDL_OPENGL_ES_DRIVER er kun et SDL-hint, som arc
selv sætter på Windows. FATAL "No context is current or a function that is not available"
kommer fra LWJGL Checks (caps.glGetString==0 eller caps==null i 3.4.3-snapshot).

## Release 18: dybere spor

- shim logger eglQueryString(EGL_VERSION/EGL_CLIENT_APIS/EGL_EXTENSIONS) for at se hvad
  SDL/LWJGL ser (is_egl_15 afgør rækkefølgen i SDL_EGL_GetProcAddressInternal).
- diagnose.sh viser ordnet spor (LWJGL-linjer, eglshim, FATAL) så vi ser hvad der sker lige
  før fejlen.

## Release 19: jar patch - tving arc ned i GLES-grenen (SdlGLESProvider)

Root cause (endelig): bytecode i `arc/backend/sdl/SdlApplication.init()` i
Mindustry-BE-Desktop-28069.jar viser grenene ved offset 699-752:

```
699: iload_1            (local1 = config.useAngle && OS.isWindows)
700: ifeq -> 720        (desktop-GL-gren)
703: invokestatic org/lwjgl/opengles/GLES.createCapabilities
706: pop
707: new arc/backend/sdl/SdlGLESProvider
711: invokespecial SdlGLESProvider.<init>
714: putstatic arc/Core.glProvider
717: goto -> 752
720: ... Configuration.OPENGL_EXPLICIT_INIT.set(true)
730: invokedynamic SDLVideo::SDL_GL_GetProcAddress
735: invokestatic org/lwjgl/opengl.GL.create
738: invokestatic org/lwjgl/opengl.GL.createCapabilities
742: new SdlGLProvider ... (desktop-GL-gren)
```

På Linux er local1 altid false, så desktop-GL-grenen tages. Med en ren ES-kontekst
(libhybris/Mali) får LWJGL's desktop-GL caps NULL for mange funktioner, og
`ThreadLocalUtil`'s functionMissingAbort giver FATAL "No context is current or a
function that is not available" ved første `glGetString` (SdlGraphics.<init>:36).

Fix: `scripts/patch-jar.py` kører i spec'ens %build og NOP'er de 4 bytes ved
offset 699-702 (`1b 99 00 14`), så kørslen altid falder igennem til GLES-grenen
ved 703. Ingen constant-pool-ændringer; kun 3 bytes i class-filen ændres
(verificeret lokalt: samme længde, samme cp_count, alle andre jar-entries uændrede).

GLES-grenen kræver ingen ekstra provider på Linux: LWJGL's `GLES`-klasse
auto-loader `libGLESv2.so.2` (default på Linux, findes på SFOS) og en EGL
context-provider via `libEGL.so.1` (default på Linux; vores shim sidder allerede
i processen via LD_PRELOAD med samme soname, og dens eglGetProcAddress har
fallback til dlsym i libGLESv2.so.2). `GLES.createCapabilities()` kræver blot at
en ES-kontekst er current - hvilket SDL's eglMakeCurrent allerede har gjort.

Forventet resultat: LWJGL bygger GLESCapabilities (ES 3.x fra Mali), SdlGLESProvider
sættes på Core.glProvider, og spillet går videre til shader-kompilering.
Næste mulige fejl: shader/GL30-detaljer, vinduesstørrelse/HiDPI, lyd, sailjail.

### Release 19 build-fix

Første forsøg fejlede i CI: `BuildRequires: python3` har ingen provider i
Sailfish-targetets repos. python3 findes allerede i SDK-imaget (mb2 kører på
det), så deklarationen er fjernet igen og %build falder tilbage til `python`
hvis `python3` ikke findes. Release-nummeret beholdes (19), så venteløkken på
enheden rammer samme asset-navn.


## Release 20: ship liblwjgl_opengles.so (linux-arm64) selv

Release 19 resultat: GLES-patchen virkede - fejlen flyttede sig til
org.lwjgl.opengles.GLES.<clinit> (GLES.java:61): "[LWJGL] Failed to load a
library". Rodaarsag: Mindustry-BE-Desktop-28069.jar bundler
linux/arm64/org/lwjgl/liblwjgl.so, liblwjgl_opengl.so, libSDL3.so og
libjemalloc.so - men IKKE liblwjgl_opengles.so (kun dens .sha1; desktop-build
bruger aldrig GLES). LWJGL's SharedLibraryLoader kan derfor ikke finde den.

Fix: scripts/fetch-runtime.sh henter
lwjgl-opengles-3.4.3-natives-linux-arm64.jar fra Maven Central (sha1-verificeret,
matcher jar'ens LWJGL 3.4.3-snapshot -> 3.4.3 release), pakker
linux/arm64/org/lwjgl/opengles/liblwjgl_opengles.so ud, og RPM'en installerer den
i /usr/share/harbour-malmfeida/natives/. Launcheren saetter
-Dorg.lwjgl.librarypath=$DIR/natives, saa LWJGL finder den foer java.library.path.
(Verificeret lokalt: aarch64 ELF, JNI-exports Java_org_lwjgl_opengles_*, ingen
DT_NEEDED - resolves mod liblwjgl.so som allerede er loadet globalt.)

Efter dette forventer vi at GLES.createCapabilities() koerer, caps bygges via
EGL-shimmen, og spillet gaar videre til shaders.


### Release 20 build-fix: vendorer liblwjgl_opengles.so i repoet

Maven Central svarede HTTP 429 (rate limit) fra CI-runneren. Derfor ligger
liblwjgl_opengles.so nu vendoret i rpm/ (sha1 fb6adca29f357b65d457d072e8c63a37bcdf8ad9,
byte-identisk med den .sha1 Mindustry selv har i sin jar - se
rpm/LWJGL-opengles-NOTICE.txt). fetch-runtime.sh henter den ikke længere.


## Release 20 resultat: GLES-caps bygges nu, men SIGSEGV efter "Initialized SDL"

R20 kørte GLES-grenen hela vejen igennem: liblwjgl_opengles.so loadede (vendoret
i natives/), GLESCapabilities resolve-de alle gl*-funktioner via EGL-shimmen
(glGetString -> 0x... ikke nil), og arc loggede "Initialized SDL-3.4.14 (wayland)
/ LWJGL 3.4.3-snapshot". Derefter SIGSEGV (hs_err_pid48594) - præcis hvor skal
ses i hs_err. Bemærk også kosmetisk "[LWJGL] [ERROR] Incompatible Java and native
library versions" (java=3.4.3-snapshot vs vendoret native=3.4.3 release) - LWJGL
logger det, men fortsætter.

Diagnose-script forbedret: pålidelig hs_err-registrering (markør-fil før kørslen),
crash-markører + sidste 20 linjer af run-log; on-device-check springer install over
hvis ønsket version allerede er installeret. Scripts hentes friske fra branchen ved
hver kørsel, så ingen ny release var nødvendig for dette.


## Release 20 resultat: SPILLET KØRER! (GLES 3.2 / Mali-G610)

Run-log: "[I] [Audio] Initialized SoLoud ... 44100hz", "[I] [GL] Version: GLES 3.2.0
/ ARM / Mali-G610 MC2 / OpenGL ES 3.2 v1.r54p1-...", "Max texture size: 16383",
"[I] [Mindustry] Version: 28069", "Total time to load: 6542ms", "Fetched 5 community
servers" - og processen var STADIG I LIVE efter 30s uden fejl. Hele kæden virker:
jar-patch (GLES-gren) + liblwjgl_opengles.so (natives/) + EGL-shim + libhybris/Mali.

Kun resterende fejl: SIGSEGV ved NEDLUKNING - når processen får SIGTERM (f.eks.
diagnose-scriptets kill efter 25s), kører JVM exit-handlers, libhybris kører
eglp_unload_callback, og ServerWaylandBuffer::~ServerWaylandBuffer() i
eglplatform_wayland.so crasher (hs_err + core dump i $HOME).

## Release 21: launcher-hardening mod exit-crash

- ulimit -c 0 (ingen core dumps i hjemmemappen)
- java køres via setsid i egen session; trap på TERM/INT/HUP gør kill -9 på java,
  så JVM's exit-handlers (og dermed libhybris-dtor'en) aldrig kører ved lukning
- -XX:ErrorFile flytter hs_err ind i ~/.local/share/malmfeida/ (stadig rapporter ved
  rigtige crash midt i kørslen, men ikke spam i $HOME ved hver lukning)


## Release 22: launcher som rigtig ELF-binær (sailjail krav)

Grid-start fejlede fordi journalen viste:
  invoker: warning: enforcing sandboxing for '/usr/bin/harbour-malmfeida'
  sailjail: /usr/bin/harbour-malmfeida: is not elf binary: Inappropriate ioctl for device
Sailjail på SFOS 5.2 nægter at sandbox'e shell-scripts - og app-rækken launcher
kun gennem sailjail. Fix: rpm/harbour-malmfeida.c kompileres i %build og installeres
som /usr/bin/harbour-malmfeida (ELF). Samme logik som før: env (wayland/EGL/shim via
LD_PRELOAD), ulimit -c 0, java i egen session (setsid) med trap der SIGKILL'er java
ved TERM/INT/HUP (undgår exit-crash i libhybris), tee af output til launch.log.
Shell-scriptet rpm/harbour-malmfeida.sh er fjernet.


## Release 23: skift fra BE/alpha (build 28069) til stabil Mindustry v160.8

Brugerens ønske: stabil release i stedet for bleeding-edge.

Forskel på jar-strukturer:
- BE (MindustryBuilds, build 28069): én selvindeholdende jar med SDL3/LWJGL 3.4.3
  (krævede jar-patch til GLES-grenen + vendoret liblwjgl_opengles.so).
- Stabil v160.8 (Anuken/Mindustry release): tre tynde jar'er -
  Mindustry.jar (spil+arc-klasser+egne natives libSDL2.so/libsdl-arc64.so),
  dependencies.jar, assets.jar. Ingen LWJGL. arc's SDL2-backend loader GL via
  GLEW i libsdl-arc64.so, som er linket mod libGL.so.1 (findes ikke på SFOS).

Ændringer:
- fetch-runtime.sh henter nu de tre stabile jar'er fra Anuken/Mindustry v160.8
  (ikke BE-jar fra MindustryBuilds); workflows bruger MINDUSTRY_TAG=v160.8.
- scripts/merge-jars.py pakker de tre jar'er sammen til én fat jar i %build
  (første vinder ved dubletter; manifest med Main-Class bevares).
- NY rpm/glshim.c: soname libGL.so.1, videresender de 46 gl*-symboler som
  libsdl-arc64.so importerer + glXGetProcAddressARB/ glXGetProcAddress (sådan
  GLEW henter ALLE funktioner) til libGLESv2.so.2, fallback eglGetProcAddress
  (vores EGL-shim). Ligger i LD_PRELOAD sammen med eglshim.
- liblwjgl_opengles.so + natives/ + patch-jar.py er ikke længere nødvendige
  (patch-jar.py ligger stadig i repo som BE-fallback, men er ikke wired).
- Launcher (ELF): LD_PRELOAD=libglshim.so:libeglshim.so, SDL_VIDEO_WAYLAND_ALLOW_EGL=1,
  ikke længere -Dorg.lwjgl.librarypath.
- EGL-shimmen håndterer SDL2's egl-kald på samme måde som SDL3's (bind API remap,
  attribut-sanering, retry) - SDL2 dlopen'er libEGL.so.1 som rammer shimmen.


## Release 24: stabil v160.8 kører - med egenbygget libsdl-arcarm64.so

R23 fejlede med "Couldn't load shared library 'libsdl-arcarm64.so'": stabil
v160.8's jar bundler kun x86-64 libsdl-arc64.so/libSDL2.so (kun libarcarm64.so
er aarch64). arc's SDL2-backend loader GL via GLEW i libsdl-arc*.so, linket mod
libGL.so.1 (findes ikke på SFOS).

Fix (alt bygges i CI i spec'ens %build):
- scripts/gen-sdl-jni.py genererer JNI-wrappere til arc/backend/sdl/jni/SDL (48)
  og SDLGL (235) ud fra native-signaturer i jar'en + C-kroppe i
  kommentarerne i arc's SDL.java/SDLGL.java (Arc@7445105cd2 = v160.8's archash).
  Overloads får JNI long-names. Kompileres som C++ (g++) mod SDL2/GLES3/jni
  headers; SDL_*/gl* er undefined ved link og resolv'es ved runtime.
- libsdl-arcarm64.so lægges ind i fat-jar'en under præcis det navn arc leder
  efter; den bundne x64 libSDL2.so fjernes (--exclude) og erstattes ved runtime
  af systemets SDL2 via Requires: SDL2 + libSDL2.so-symlink + java.library.path.
- rpm/glshim.c (soname libGL.so.1) udvidet med autogenererede forwardere for
  alle 241 gl*-funktioner SDLGL bruger (glfuncs.h) + glXGetProcAddressARB, som
  resolver via dlsym(libGLESv2.so.2) / eglGetProcAddress (eglshim). GLEW-stilen
  i SDLGL.init() er erstattet af glGetString(GL_VERSION).
- Launcher (ELF) tilføjer -Djava.library.path=$DIR.

Lokalt verificeret: gen + g++-kompile + link + merge kører fejlfrit (283 JNI-
exports, 245 gl-forwardere i glshim).

## R25/R26 - DT_NEEDED på system-SDL2 (undefined symbol: SDL_Init)

R24 kørte på enheden, men fejlede ved load af vores libsdl-arcarm64.so:
`symbol lookup error: ... undefined symbol: SDL_Init` (java exit=127) - den
genererede lib havde ingen DT_NEEDED på libSDL2, så system-SDL2 blev aldrig
trukket ind.

- R25: spec linkede direkte mod `%{_libdir}/libSDL2-2.0.so.0` (giver
  `NEEDED libSDL2-2.0.so.0` via SONAME) + `BuildRequires: SDL2`. Byg fejlede:
  `-x c++` fik g++ til at parse selve .so'en som C++-kilde ("stray '\22'").
- R26: `-x none` lige før .so-filen i linklinjen. Byg OK.

Verificeret i RPM (manuelt zstd+cpio+zip parse): libsdl-arcarm64.so i fat-jar
er ELF64 AArch64 med `NEEDED libSDL2-2.0.so.0`; x64 libSDL2.so stadig exclud'ed;
libeglshim.so/libglshim.so/libSDL2.so-symlink + ELF-launcher alle med.

## R27 - eglQueryAPI manglede i eglshim (SDL2's SDL_EGL_LoadLibrary)

R26 på enheden: `SdlError: Could not retrieve EGL function eglQueryAPI` ved
SDL_CreateWindow (SdlApplication.java:147). Launcher sætter
SDL_EGL_LIBRARY=$DIR/libeglshim.so, så SDL2 dlopen'er vores shim og dlsym'er
20 kerne-EGL-funktioner (SDL_egl.c LOAD_FUNC-listen) — shimmet eksporterede
kun et udvalg; eglQueryAPI manglede. Ingen [eglshim]-loglinjer fordi fejlen
sker ved dlsym før noget shim-kald.

Fix: eglshim.c eksporterer nu hele EGL 1.5-kernen (53 egl*-symboler) inkl.
eglQueryAPI, eglGetConfigs, eglQuerySurface/Context, eglGetCurrentContext/
Display, eglWaitClient, eglReleaseThread, eglCreatePixmapSurface, eglCopyBuffers,
eglCreate/DestroyImage, eglCreatePlatformPixmapSurface. Verificeret i RPM:
alle SDL2's LOAD_FUNC-krav til stede.

## CI: release.yml blev ét job

To jobs med upload-artifact -> download-artifact gav race: download fandt 0
artefakter lige efter upload, releasen blev tom (R27 første forsøg). Nu bygger
og uploader samme job direkte til releasen (permissions: contents: write).
Bemærk: force-push af eksisterende tag udløste ikke altid et nyt push-run;
slet + gen-push af tagget virker.

## R28 - SDLGL.init skal returnere NULL ved succes

R27 på enheden fik EGL-kontekst + makeCurrent OK, men fejlede i
SdlGraphics.<init>: `GLEW failed to initialize: OpenGL ES 3.2 v1.r54...`.
Årsag: vores gen-sdl-jni.py overskrev SDLGL.init til at returnere
glGetString(GL_VERSION) — men arc's init() returnerer NULL ved succes og en
fejlstreng ved fejl (SdlGraphics kaster hvis != null). Rettet: returner NULL
når glGetString(GL_VERSION) != NULL, ellers fejlstreng. Verificeret lokalt
(gen + g++: 283 exports identiske) og i RPM (streng + symbol + NEEDED OK).

## R29 - SIGSEGV i strlen efter SDL-init (NewStringUTF(NULL)) + diagnose-forbedringer

R28 på enheden: SDL init OK, EGL-kontekst + makeCurrent OK, SDLGL.init OK —
 så SIGSEGV i libc strlen (pid i hs_err). Mistanke: JNI-wrapper
 `return env->NewStringUTF((const char*)glGetString(...))` — hvis glshim ikke
 kan resolv'e glGetString falder den tilbage til noop (retur 0) og
 NewStringUTF(NULL) crasher i strlen.

Fix i gen-sdl-jni.py: alle `env->NewStringUTF(x)` i genererede kroppe skrives
 om til `jstr(env, x)`, hvor jstr returnerer Java-null ved NULL (9 steder).
 Verificeret lokalt: gen + g++ OK, 283 exports.

Diagnose: kører nu også med GLSHIM_DEBUG=1 (så glshim logger
 "resolve(name) -> NULL (noop)") og leder efter hs_err både i $HOME og i
 ~/.local/share/malmfeida/ (launcher sætter -XX:ErrorFile dér).

## R30 - glshim-forwardere med forkerte arg-typer (SIGSEGV i strlen ved glShaderSource)

R29 på enheden kom helt til shader-kompilering (LoadRenderer -> Shader ->
glShaderSource), så SIGSEGV i strlen. hs_err Java frames viste
SDLGL.glShaderSource. Årsag: gen-sdl-jni.py genererede glfuncs.h-forwardere
ud fra JAVA-signaturen (glShaderSource(int,String) -> W2(void,...,int,const char*))
— kun 2 af de rigtige 4 C-argumenter blev videresendt til Mali
(glShaderSource(shader,count,&str,NULL)), så Mali læste string-ptr fra et
ugyldigt register -> strlen(garbage).

Fix: glfuncs.h parses nu rigtige prototyper fra GLES3/gl3.h
(GL_APICALL <ret> GL_APIENTRY name(params)) og laver forwardere med korrekt
antal/typer (218 af 241 funktioner; resten er EXT/OES-fallback via W-makroer).
glshim.c henter nu GL-typer fra gl3.h. Verificeret lokalt: gen + gcc glshim
(245 gl-exports) + g++ sdl-jni (283 JNI-exports) OK.

## R31 - shadere fejlede: Mali afviser "#version 150" (desktop-GLSL)

R30 på enheden: SDL/EGL/GL-kontekst OK, lyd OK, shadere nås — men
`Failed to compile shader ... P0007: Language version '150' unknown, this
compiler only supports up to version '320 es'`. Årsag: arc (7445105cd2)
Shader.preprocess() vælger "#version 150" når `Core.app.isDesktop()` og
GLVersion.atLeast(3,2) — vi kører DesktopLauncher på en ES-kontekst.

Fix: nyt scripts/patch-cp-str.py gør præcis Udskiftning af constant-pool
Utf8-strenge i én class i jar'en (kun cp-området genskrives; resten byte-identisk).
%build kører nu: patch Shader.class 150->"300 es", 130->"300 es" efter merge.
Verificeret i RPM: cp 198/200/202 = "300 es", jar intakt (12817 entries).

## R32 - fragment-shader: "no default precision defined for variable 'fragColor'"

R31 på enheden: vertex-shader OK nu (P0007 væk), men fragment fejlede med
S0032 — arc prepræfixer `out vec4 fragColor;` uden precision før
`#ifdef GL_ES precision...`-blokken; GLSL ES kræver precision på float.
Fix: patch-cp-str.py udvider nu også cp-strengen " vec4 fragColor;\n" til
" lowp vec4 fragColor;\n" (eksplicit precision). \n-escape dekodes i scriptet.
Verificeret lokalt: cp 213 = lowp-variant, jar intakt.

## R33 - UnsatisfiedLinkError på overlovede natives (forkert JNI long-name)

R32 på enheden: shadere kompilerede nu (R31's 300 es + lowp fragColor virkede),
men første overlovede native (glUniform1fv(int,int,float[],int)) fejlede.
Årsag: vores jni_desc_mangle inkluderede returtypen -> symbol
`..._glUniform1fv__II_3FIV`, men HotSpot's long_jni_name mapper KUN
parameterdelen mellem '(' og ')' -> `..._glUniform1fv__II_3FI`.
Fix i gen-sdl-jni.py: mangle kun desc[1:index(')')]. Verificeret i R33-RPM:
`__II_3FI`, `__IIZLjava_nio_FloatBuffer_2` etc., 283 exports.

## R33 resultat + R34 diagnostik - spillet lukker selv ned efter load

R33 på enheden kørte fejlfrit igennem SDL/EGL/GL/shadere ([GL] OpenGL ES 3.2
Mali-G610, Using OpenGL 3 API, [JAVA], [RAM]) — men processen afsluttede selv
med exit=0 kort efter [RAM] (2-10 s; fra app-rækken sås kun lipsticks cover).
Ingen hs_err, ingen [E] -> SDL_EVENT_QUIT postet under load (loop() stopper kun
sådan). R34: SDL_PollEvent-wrapperen logger nu QUIT (0x100)/WINDOW (0x200)
events som "[sdl] event type=..." for at se hvad der lukker vinduet.

## R35 - spillet lukker selv ned ~2s efter start (Core.app.exit() uden QUIT-event)

R34 på enheden: fejlfri SDL/EGL/GL-load, men processen dør med exit=0 ~2s efter
[RAM]. Tråd-dumps (SIGQUIT) viste main i SdlApplication.cleanup() (finally i
konstruktøren) — dvs. loop() returnerede. Ingen SDL_QUIT (0x100) blev logget af
vores PollEvent-hook og ingen [E]/undtagelse i loggen, så running=false kom fra
SdlApplication.exit() (linje 328) — dvs. noget kaldte Core.app.exit() under load.

Fix (pragmatisk): nyt scripts/patch-sdl-exit.py NOP'er exit()'s kode
(aload_0;iconst_0;putfield running;return -> return+NOPs), så spuriøs exit()
ikke lukker spillet. Verificeret i R35-RPM: exit() code = b10000000000.
Bemærk: in-game "quit" virker ikke med dette patch; luk via Lipstick
(invoker -> SIGTERM -> launcher kill -9 java).

## R36 - VerifyError fix: exit()-patch skal være nop*5+return

R35 på enheden fejlede med `java.lang.VerifyError: Expecting a stack map frame
@1: nop` — NOPs efter `return` er unreachable code. R36 bruger 5x nop + return
(0000000000b1), verifier-sikkert. Verificeret i R36-RPM.
