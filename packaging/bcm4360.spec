Name:           bcm4360-firmware
Version:        1.2.2
Release:        1%{?dist}
Summary:        Firmware data for the open Broadcom BCM4360 driver

License:        GPL-2.0-only AND LicenseRef-Broadcom
URL:            https://github.com/orrisroot/bcm4360
Source0:        bcm4360-%{version}.tar.gz
Source1:        wlc_hybrid.o_shipped
# Broadcom's object is needed to build, but is proprietary: keep it out of
# source RPMs by default (rpmbuild -bs then produces a .nosrc.rpm).  Define
# with_blob (e.g. rpmbuild --define "with_blob 1") to include it in a .src.rpm.
%if %{?with_blob:0}%{!?with_blob:1}
NoSource:       1
%endif
BuildArch:      noarch
BuildRequires:  python3

%description
Firmware data (MAC microcode, PHY/radio tables and CLM regulatory database)
for the bcm4360_open mac80211 driver, cut from Broadcom's 6.30.223.271
release.  This package contains Broadcom's proprietary data.

%package -n bcm4360-dkms
Summary:        Broadcom BCM4360 Wi-Fi driver (DKMS)
Requires:       dkms
Requires:       kernel-devel
Provides:       bcm4360-kmod = %{version}-%{release}

%description -n bcm4360-dkms
DKMS source for the bcm4360 driver: Broadcom's 802.11 core with the open
hardware layers.  This package is independent of bcm4360-open-dkms.

%package -n bcm4360-open-dkms
Summary:        Open Broadcom BCM4360 Wi-Fi driver (DKMS)
Requires:       bcm4360-firmware = %{version}-%{release}
Requires:       dkms
Requires:       kernel-devel
Provides:       bcm4360-open-kmod = %{version}-%{release}

%description -n bcm4360-open-dkms
DKMS source for the bcm4360_open mac80211 driver, which drives the BCM4360
without Broadcom's 802.11 code.  It needs bcm4360-firmware, but does not
depend on bcm4360-dkms and does not install any fallback driver or service.

%prep
%autosetup -n bcm4360-%{version}

%build
python3 scripts/bcm4360-fwcut.py %{SOURCE1} bcm4360-data.bin

%install
# firmware
install -d -m 0755 %{buildroot}%{_prefix}/lib/firmware/bcm4360
install -m 0644 bcm4360-data.bin \
    %{buildroot}%{_prefix}/lib/firmware/bcm4360/bcm4360-data.bin
install -d -m 0755 %{buildroot}%{_sysconfdir}/modprobe.d

# bcm4360-dkms: Broadcom's core with the open layers
d=%{buildroot}%{_prefix}/src/bcm4360-%{version}
install -d -m 0755 "$d/lib" "$d/scripts"
cp -a Makefile dkms.conf LICENSE README.md "$d/"
cp -a src hybrid open "$d/"
install -m 0755 scripts/mkhybrid.sh "$d/scripts/mkhybrid.sh"
install -m 0644 %{SOURCE1} "$d/lib/wlc_hybrid.o_shipped"
install -m 0644 modprobe.d/bcm4360.conf \
    %{buildroot}%{_sysconfdir}/modprobe.d/bcm4360.conf

# bcm4360-open-dkms: the open mac80211 driver alone (no fallback)
o=%{buildroot}%{_prefix}/src/bcm4360-open-%{version}
install -d -m 0755 "$o"
cp -a Makefile LICENSE README.md "$o/"
cp -a src open drv "$o/"
sed 's/@VERSION@/%{version}/' dkms-open.conf > "$o/dkms.conf"
chmod 0644 "$o/dkms.conf"
install -m 0644 packaging/bcm4360-open.conf \
    %{buildroot}%{_sysconfdir}/modprobe.d/bcm4360-open.conf

%post -n bcm4360-dkms
dkms remove -m bcm4360 -v %{version} --all >/dev/null 2>&1 || :
dkms add -m bcm4360 -v %{version} >/dev/null 2>&1 || :
dkms build -m bcm4360 -v %{version} >/dev/null 2>&1 || :
dkms install -m bcm4360 -v %{version} >/dev/null 2>&1 || :

%preun -n bcm4360-dkms
if [ $1 -eq 0 ]; then
    dkms remove -m bcm4360 -v %{version} --all >/dev/null 2>&1 || :
fi

%post -n bcm4360-open-dkms
dkms remove -m bcm4360-open -v %{version} --all >/dev/null 2>&1 || :
dkms add -m bcm4360-open -v %{version} >/dev/null 2>&1 || :
dkms build -m bcm4360-open -v %{version} >/dev/null 2>&1 || :
dkms install -m bcm4360-open -v %{version} >/dev/null 2>&1 || :

%preun -n bcm4360-open-dkms
if [ $1 -eq 0 ]; then
    dkms remove -m bcm4360-open -v %{version} --all >/dev/null 2>&1 || :
fi

%files
%doc packaging/README.firmware
%dir %{_prefix}/lib/firmware/bcm4360
%{_prefix}/lib/firmware/bcm4360/bcm4360-data.bin

%files -n bcm4360-dkms
%{_prefix}/src/bcm4360-%{version}
%config(noreplace) %{_sysconfdir}/modprobe.d/bcm4360.conf

%files -n bcm4360-open-dkms
%{_prefix}/src/bcm4360-open-%{version}
%config(noreplace) %{_sysconfdir}/modprobe.d/bcm4360-open.conf

%changelog
* Fri Jan 01 2027 Yoshihiro OKUMURA <orrisroot@gmail.com> - 1.2.2-1
- Initial RPM packaging from the orrisroot fork with upstream PR fixes
- Split firmware, bcm4360-dkms and standalone bcm4360-open-dkms
