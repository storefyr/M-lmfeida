%define mindustry_tag v160.8

Name:           harbour-malmfeida
Version:        160.8
Release:        23%{?dist}
AutoReqProv:    no
BuildRequires:  gcc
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

%description
Málmfeida er en afgrening af Mindustry (https://github.com/Anuken/Mindustry) til Sailfish OS.
Pakken kører stabil Mindustry %{mindustry_tag} nativt på en bundtet OpenJDK 17 JRE (aarch64)
via SDL2/Wayland/EGL (libhybris) – helt uden Android App Support (Alien Dalvik) og uden
noget fra Google.

På SFOS findes kun OpenGL ES (Mali via libhybris), så to små shims følger med:
libeglshim.so (soname libEGL.so.1: remap af eglBindAPI til ES, sanering af
eglCreateContext-attributter, gl*-fallback via libGLESv2) og libglshim.so
(soname libGL.so.1: videresender GLEW/glXGetProcAddressARB + de importerede
gl*-symboler til libGLESv2.so.2). Begge ligger i LD_PRELOAD via launcheren.

Spillet gemmer data i ~/.local/share/malmfeida (MINDUSTRY_DATA_DIR).

%prep

%build
# Launcher skal være en rigtig ELF-binær - sailjail på SFOS nægter at sandbox'e
# shell-scripts ("is not elf binary"), så app-rækkestart fejler med et script.
gcc -O2 -Wall -o harbour-malmfeida %{SOURCE3}
gcc -shared -fPIC -O2 -Wall -Wl,-soname,libEGL.so.1 -o eglshim.so %{SOURCE5} -ldl
gcc -shared -fPIC -O2 -Wall -Wl,-soname,libGL.so.1 -o glshim.so %{SOURCE6} -ldl
# Pak stabil Mindustry's tre jar'er (spil + dependencies + assets) sammen til én
PY=python3
command -v python3 >/dev/null 2>&1 || PY=python
$PY %{SOURCE9} Mindustry-fat.jar %{SOURCE0} %{SOURCE7} %{SOURCE8}

%install
install -D -m 0644 Mindustry-fat.jar %{buildroot}%{_datadir}/harbour-malmfeida/Mindustry.jar
mkdir -p %{buildroot}%{_datadir}/harbour-malmfeida/jre
tar -xzf %{SOURCE1} -C %{buildroot}%{_datadir}/harbour-malmfeida/jre --strip-components=1
install -D -m 0644 %{SOURCE2} %{buildroot}%{_datadir}/applications/harbour-malmfeida.desktop
install -D -m 0755 harbour-malmfeida %{buildroot}%{_bindir}/harbour-malmfeida
install -D -m 0644 %{SOURCE4} %{buildroot}%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
install -D -m 0755 eglshim.so %{buildroot}%{_datadir}/harbour-malmfeida/libeglshim.so
install -D -m 0755 glshim.so %{buildroot}%{_datadir}/harbour-malmfeida/libglshim.so

%files
%{_datadir}/harbour-malmfeida/
%{_datadir}/applications/harbour-malmfeida.desktop
%{_bindir}/harbour-malmfeida
%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
