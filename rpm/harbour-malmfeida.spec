%define mindustry_build 28069

Name:           harbour-malmfeida
Version:        160.8
Release:        11%{?dist}
AutoReqProv:    no
BuildRequires:  gcc
Summary:        Málmfeida - Mindustry til Sailfish OS (nativ, uden Android App Support)
License:        GPL-3.0-only
URL:            https://github.com/storefyr/M-lmfeida
Source0:        Mindustry-BE-Desktop-%{mindustry_build}.jar
Source1:        openjdk17-jre-aarch64.tar.gz
Source2:        harbour-malmfeida.desktop
Source3:        harbour-malmfeida.sh
Source4:        harbour-malmfeida.png
Source5:        eglshim.c

%description
Málmfeida er en afgrening af Mindustry (https://github.com/Anuken/Mindustry) til Sailfish OS.
Pakken kører spillets desktop-JAR nativt på en bundtet OpenJDK 17 JRE (aarch64) via det
bundledede SDL3/Wayland/EGL (libhybris) – helt uden Android App Support (Alien Dalvik) og uden
noget fra Google.

Spillet gemmer data i ~/.local/share/malmfeida (MINDUSTRY_DATA_DIR).

%prep

%build
gcc -shared -fPIC -O2 -Wall -Wl,-soname,libEGL.so.1 -o eglshim.so %{SOURCE5} -ldl

%install
install -D -m 0644 %{SOURCE0} %{buildroot}%{_datadir}/harbour-malmfeida/Mindustry.jar
mkdir -p %{buildroot}%{_datadir}/harbour-malmfeida/jre
tar -xzf %{SOURCE1} -C %{buildroot}%{_datadir}/harbour-malmfeida/jre --strip-components=1
install -D -m 0644 %{SOURCE2} %{buildroot}%{_datadir}/applications/harbour-malmfeida.desktop
install -D -m 0755 %{SOURCE3} %{buildroot}%{_bindir}/harbour-malmfeida
install -D -m 0644 %{SOURCE4} %{buildroot}%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
install -D -m 0755 eglshim.so %{buildroot}%{_datadir}/harbour-malmfeida/libeglshim.so

%files
%{_datadir}/harbour-malmfeida/
%{_datadir}/applications/harbour-malmfeida.desktop
%{_bindir}/harbour-malmfeida
%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
