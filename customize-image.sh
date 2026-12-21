#!/bin/bash
set -euo pipefail
[[ $1 == resolute && $3 == kickpi-k11c-v12 && $5 == arm64 ]]
export DEBIAN_FRONTEND=noninteractive
cd /tmp/overlay
apt-get -o Acquire::Retries=4 update
apt-get install -y --no-install-recommends dkms build-essential libelf-dev libssl-dev libzstd-dev pahole bc flex bison u-boot-tools initramfs-tools iw bluez alsa-utils
install -m644 boot.cmd /boot/boot.cmd
mkimage -C none -A arm -T script -d /boot/boot.cmd /boot/boot.scr
cat >/boot/armbianEnv.txt <<'ENV'
verbosity=1
bootlogo=true
console=both
extraargs=cma=256M
overlay_prefix=rk35xx
fdtfile=rockchip/rk3566-kickpi-k11c-v12.dtb
ENV
chmod +x /etc/kernel/postinst.d/initramfs-tools
apt-get install -y --no-install-recommends ./linux-*.deb
k=6.1.172-vendor-rk35xx
test -s "/boot/vmlinuz-$k"
test -d "/boot/dtb-$k"
ln -sfn "vmlinuz-$k" /boot/Image
ln -sfn "dtb-$k" /boot/dtb
# No systemd-tmpfiles in this chroot. BSP 0.1.1 locks boot image updates here.
mkdir -p /run/lock
apt-get install -y --no-install-recommends ./k11c-*.deb
/usr/lib/k11c/check
grep -Fx "OK $k" /var/lib/k11c/status
apt-mark hold linux-image-vendor-rk35xx linux-headers-vendor-rk35xx linux-dtb-vendor-rk35xx
dpkg-query -W plasma-desktop kwin-wayland sddm k11c-bsp
