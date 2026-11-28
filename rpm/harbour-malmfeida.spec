%define android_build 28069

Name:           harbour-malmfeida
Version:        160.8
Release:        2%{?dist}
Summary:        Málmfeida - Mindustry til Sailfish OS
License:        GPL-3.0-only
URL:            https://github.com/storefyr/M-lmfeida
Source0:        Mindustry-BE-Android-%{android_build}.apk
Source1:        harbour-malmfeida.desktop
Source2:        harbour-malmfeida.sh
Source3:        harbour-malmfeida.png

%description
Málmfeida er en afgrening af Mindustry (https://github.com/Anuken/Mindustry) til Sailfish OS.
Pakken indeholder den officielle Android-udgave af spillet. Ved første start installeres
APK'en i Android App Support (Alien Dalvik) via apkd-install, og spillet startes via
apkd-launcher. Kræver Sailfish OS med Android App Support.

%prep

%build

%install
install -D -m 0644 %{SOURCE0} %{buildroot}%{_datadir}/harbour-malmfeida/Mindustry.apk
install -D -m 0644 %{SOURCE1} %{buildroot}%{_datadir}/applications/harbour-malmfeida.desktop
install -D -m 0755 %{SOURCE2} %{buildroot}%{_bindir}/harbour-malmfeida
install -D -m 0644 %{SOURCE3} %{buildroot}%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png

%files
%{_datadir}/harbour-malmfeida/Mindustry.apk
%{_datadir}/applications/harbour-malmfeida.desktop
%{_bindir}/harbour-malmfeida
%{_datadir}/icons/hicolor/86x86/apps/harbour-malmfeida.png
