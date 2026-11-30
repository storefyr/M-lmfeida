%define mindustry_tag v160.8
# softgl=1 (standard): spillet får en Mesa llvmpipe software-GL-kontekst fra
# pakken malmfeida-softgl (privat bundt) — Mali/libhybris røres aldrig, og
# desktop-GLSL ("#version 150") kompilerer uændret, så GLSL-patch'et nedenfor
# springes over. softgl=0: gammel fallback via eglshim/glshim mod libhybris-GLES.
%define softgl 1

Name:           harbour-malmfeida
Version:        160.8
Release:        37%{?dist}
AutoReqProv:    no
BuildRequires:  gcc gcc-c++ SDL2
Requires:       SDL2
Summary:        Málmfeida - Mindustry til Sailfish OS (nativ, uden Android App Support)
License:        GPL-3.0-only
URL:            https://github.com/storefyr/M-lmfeida
Source0:        Mindustry.jar
Source1:        openjdk17-jre-aarch64.tar.gz
Source2:        harbour-malmfeida.desktop
Source3:        harbour-malmfeida.c
Source4:        harbour-malmfeida.png
Source5:        eglshim.c
Source6:        glshim.c
Source7:        dependencies.jar
Source8:        assets.jar
Source9:        merge-jars.py
Source10:       native-headers.tar.gz
Source11:       gen-sdl-jni.py
Source12:       arc-jni.tar.gz
Source13:       patch-cp-str.py
Source14:       patch-sdl-exit.py

%description
Málmfeida er en afgrening af Mindustry (https://github.com/Anuken/Mindustry) til Sailfish OS.
Pakken kører stabil Mindustry %{mindustry_tag} nativt på en bundtet OpenJDK 17 JRE (aarch64)
via SDL2/Wayland/EGL (libhybris) – helt uden Android App Support (Alien Dalvik) og uden
noget fra Google.

Som standard bruges Mesa llvmpipe software-GL fra pakken malmfeida-softgl
(privat bundt i /usr/share/harbour-malmfeida/softgl): launcheren sætter
LD_LIBRARY_PATH/SDL_EGL_LIBRARY/SDL_OPENGL_LIBRARY derhen, så SDL får en
ren CPU-GL-kontekst (desktop-GL via llvmpipe) præsenteret via wl_shm på
Wayland — Mali/libhybris røres slet ikke (Mali-driveren på Jolla Phone 2026
SIGSEGV'er i libhybris ved eglCreateWindowSurface).

Fallback (MALMFEIDA_SOFTGL=0 eller uden softgl-pakken): to små shims følger
med — libeglshim.so (soname libEGL.so.1: remap af eglBindAPI til ES, sanering
af eglCreateContext-attributter, gl*-fallback via libGLESv2) og libglshim.so
(soname libGL.so.1: videresender GLEW/glXGetProcAddressARB + de importerede
gl*-symboler til libGLESv2.so.2). Begge ligger i LD_PRELOAD via launcheren.

Spillet gemmer data i ~/.local/share/malmfeida (MINDUSTRY_DATA_DIR).

%prep

%build
# Launcher skal være en rigtig ELF-binær - sailjail på SFOS nægter at sandbox'e
# shell-scripts ("is not elf binary"), så app-rækkestart fejler med et script.
gcc -O2 -Wall -o harbour-malmfeida %{SOURCE3}
gcc -shared -fPIC -O2 -Wall -Wl,-soname,libEGL.so.1 -o eglshim.so %{SOURCE5} -ldl
tar -xzf %{SOURCE10} -C .
tar -xzf %{SOURCE12} -C .
PY=python3
command -v python3 >/dev/null 2>&1 || PY=python
# Byg libsdl-arcarm64.so: JNI-wrappere genereres fra jar-klasserne + arc's
# SDL.java/SDLGL.java (jnigen-kommentarer), kompileres som C++ mod SDL2/GLES3-headers.
# SDL_*/gl*-symboler resolv'es ved runtime (system-SDL2 + vores glshim).
$PY %{SOURCE11} %{SOURCE0} SDL.java SDLGL.java sdl-jni.c glfuncs.h GLES3/gl3.h
gcc -shared -fPIC -O2 -Wall -I. -Wl,-soname,libGL.so.1 -o glshim.so %{SOURCE6} -ldl
g++ -shared -fPIC -O2 -fpermissive -w -Ijni -ISDL2 -I. -x c++ -o libsdl-arcarm64.so sdl-jni.c -x none %{_libdir}/libSDL2-2.0.so.0 -ldl
# Pak stabil Mindustry's tre jar'er sammen til én fat jar; drop den bundne x64
# libSDL2.so (vi bruger systemets SDL2 via java.library.path) og læg vores
# libsdl-arcarm64.so ind under det navn arc's loader leder efter.
$PY %{SOURCE9} Mindustry-fat.jar %{SOURCE0} %{SOURCE7} %{SOURCE8} --exclude libSDL2.so --add libsdl-arcarm64.so=libsdl-arcarm64.so
# arc's Shader.preprocess() vælger "#version 150" (desktop-GLSL). Patch til
# "300 es" er kun nødvendigt på Mali-fallback-stien (softgl=0, hvor ES-
# kompilatoren kun går til "320 es"); med softgl=1 (llvmpipe desktop-GL)
# kompilerer upstream-"#version 150" uændret, så patch'et springes over.
%if 0%{!?softgl}
$PY %{SOURCE13} Mindustry-fat.jar arc/graphics/gl/Shader.class 150="300 es" 130="300 es" ' vec4 fragColor;\n'=' lowp vec4 fragColor;\n'
%endif
# SdlApplication.exit() gøres til no-op: noget kalder Core.app.exit() ~2s efter
# start (ingen QUIT-event, ingen undtagelse, exit=0) og lukker spillet ned.
$PY %{SOURCE14} Mindustry-fat.jar

%install
install -D -m 0644 Mindustry-fat.jar %{buildroot}%{_datadir}/harbour-malmfeida/Mindustry.jar
mkdir -p %{buildroot}%{_datadir}/harbour-malmfeida/jre
tar -xzf %{SOURCE1} -C %{buildroot}%{_datadir}/harbour-malmfeida/jre --strip-components=1
install -D -m 0644 %{SOURCE2} %{buildroot}%{_datadir}/applications/harbour-malmfeida.desktop
install -D -m 0755 harbour-malmfeida %{buildroot}%{_bindir}/harbour-malmfeida
install -D -m 0644 %{SOURCE4} %{buildroot}%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
install -D -m 0755 eglshim.so %{buildroot}%{_datadir}/harbour-malmfeida/libeglshim.so
install -D -m 0755 glshim.so %{buildroot}%{_datadir}/harbour-malmfeida/libglshim.so
# symlink så System.loadLibrary("SDL2") (java.library.path) finder systemets SDL2
ln -s %{_libdir}/libSDL2-2.0.so.0 %{buildroot}%{_datadir}/harbour-malmfeida/libSDL2.so

%files
%{_datadir}/harbour-malmfeida/
%{_datadir}/applications/harbour-malmfeida.desktop
%{_bindir}/harbour-malmfeida
%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
