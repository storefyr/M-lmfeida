%define android_build 28069

Name:           harbour-malmfeida
Version:        160.8
Release:        1%{?dist}
Summary:        Málmfeida - Mindustry til Sailfish OS
License:        GPL-3.0-only
URL:            https://github.com/storefyr/M-lmfeida
Source0:        https://github.com/Anuken/MindustryBuilds/releases/download/%{android_build}/Mindustry-BE-Android-%{android_build}.apk
Source1:        harbour-malmfeida.desktop
Source2:        harbour-malmfeida.sh
Source3:        harbour-malmfeida.png

%description
Málmfeida er en afgrening af Mindustry (https://github.com/Anuken/Mindustry) til Sailfish OS.
Pakken installerer den officielle Android-udgave af spillet i Android App Support
(Alien Dalvik) via apkd og tilføjer et ikon i app-rækken.

Kræver Sailfish OS med aktiveret Android App Support.

%prep

%build

%install
install -D -m 0644 %{SOURCE0} %{buildroot}%{_datadir}/harbour-malmfeida/Mindustry.apk
install -D -m 0644 %{SOURCE1} %{buildroot}%{_datadir}/applications/harbour-malmfeida.desktop
install -D -m 0755 %{SOURCE2} %{buildroot}%{_bindir}/harbour-malmfeida
install -D -m 0644 %{SOURCE3} %{buildroot}%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png

%post
if [ -x /usr/bin/pkcon ]; then
    ( sleep 15 && pkcon install-local -y %{_datadir}/harbour-malmfeida/Mindustry.apk ) >/dev/null 2>&1 &
fi

%files
%{_datadir}/harbour-malmfeida/Mindustry.apk
%{_datadir}/applications/harbour-malmfeida.desktop
%{_bindir}/harbour-malmfeida
%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
