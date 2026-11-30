%define mindustry_build 28069

Name:           harbour-malmfeida
Version:        160.8
Release:        22%{?dist}
AutoReqProv:    no
BuildRequires:  gcc
Summary:        Málmfeida - Mindustry til Sailfish OS (nativ, uden Android App Support)
License:        GPL-3.0-only
URL:            https://github.com/storefyr/M-lmfeida
Source0:        Mindustry-BE-Desktop-%{mindustry_build}.jar
Source1:        openjdk17-jre-aarch64.tar.gz
Source2:        harbour-malmfeida.desktop
Source3:        harbour-malmfeida.c
Source4:        harbour-malmfeida.png
Source5:        eglshim.c
Source6:        patch-jar.py
Source7:        liblwjgl_opengles.so

%description
Málmfeida er en afgrening af Mindustry (https://github.com/Anuken/Mindustry) til Sailfish OS.
Pakken kører spillets desktop-JAR nativt på en bundtet OpenJDK 17 JRE (aarch64) via det
bundledede SDL3/Wayland/EGL (libhybris) – helt uden Android App Support (Alien Dalvik) og uden
noget fra Google.

Spillet gemmer data i ~/.local/share/malmfeida (MINDUSTRY_DATA_DIR).

%prep

%build
# Launcher skal være en rigtig ELF-binær - sailjail på SFOS nægter at sandbox'e
# shell-scripts ("is not elf binary"), så app-rækkestart fejler med et script.
gcc -O2 -Wall -o harbour-malmfeida %{SOURCE3}
gcc -shared -fPIC -O2 -Wall -Wl,-soname,libEGL.so.1 -o eglshim.so %{SOURCE5} -ldl
# Patch jar'en så arc's SdlApplication.init() altid tager GLES-grenen
# (GLES.createCapabilities + SdlGLESProvider) - desktop-GL virker ikke med
# den rene OpenGL ES-kontekst fra libhybris/Mali på Sailfish OS.
cp %{SOURCE0} Mindustry-patched.jar
PY=python3
command -v python3 >/dev/null 2>&1 || PY=python
$PY %{SOURCE6} Mindustry-patched.jar

%install
install -D -m 0644 Mindustry-patched.jar %{buildroot}%{_datadir}/harbour-malmfeida/Mindustry.jar
mkdir -p %{buildroot}%{_datadir}/harbour-malmfeida/jre
tar -xzf %{SOURCE1} -C %{buildroot}%{_datadir}/harbour-malmfeida/jre --strip-components=1
install -D -m 0644 %{SOURCE2} %{buildroot}%{_datadir}/applications/harbour-malmfeida.desktop
install -D -m 0755 harbour-malmfeida %{buildroot}%{_bindir}/harbour-malmfeida
install -D -m 0644 %{SOURCE4} %{buildroot}%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
install -D -m 0755 eglshim.so %{buildroot}%{_datadir}/harbour-malmfeida/libeglshim.so
# LWJGL GLES native (mangler i Mindustry desktop-jar); launcher peger på den via -Dorg.lwjgl.librarypath
install -D -m 0755 %{SOURCE7} %{buildroot}%{_datadir}/harbour-malmfeida/natives/liblwjgl_opengles.so

%files
%{_datadir}/harbour-malmfeida/
%{_datadir}/applications/harbour-malmfeida.desktop
%{_bindir}/harbour-malmfeida
%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
