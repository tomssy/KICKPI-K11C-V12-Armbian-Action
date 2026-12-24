#!/bin/bash
set -euo pipefail
(cd vendor && sha256sum -c ../vendor.sha256)
profile=${1:-display-opp}
d=framework/userpatches
mkdir -p "$d"/{config/boards,overlay}
cp kickpi-k11c-v12.csc "$d/config/boards/"
cp customize-image.sh "$d/"
python3 -B packaging/build.py "$profile" "$d/overlay"
cp vendor/boot/boot.cmd "$d/overlay/"
suffix=26.11.6_arm64__6.1.172-Sa0e0-D37c2-Pbe94-Cf644-H4b9b-HK01ba-Vc222-Bb2d8-R448a.deb
while read -r component folder hash; do
    pkg="linux-$component-vendor-rk35xx"
    target="$d/overlay/$pkg.deb"
    for mirror in https://apt.armbian.com https://mirrors.dotsrc.org/armbian-apt https://mirrors.tuna.tsinghua.edu.cn/armbian; do
        if curl -fLsS --connect-timeout 15 --max-time 120 --retry 1 "$mirror/pool/main/l/$folder/${pkg}_$suffix" -o "$target" && echo "$hash  $target" | sha256sum -c -; then break; fi
    done
    echo "$hash  $target" | sha256sum -c -
done <<'KERNEL'
image linux-6.1.172 16685f82f1e8597db8945e63a41f577d52d5db2a6a7d8f4530536739dc2690a2
dtb linux-dtb-vendor-rk35xx 1f3473fcc236a214687e5c730811f8a64ef582e1c2b4585c63b636a2219afd09
headers linux-headers-vendor-rk35xx 0e77f95fef225c3ef08acb3d5093dd92d7c43aa23a5a371d736904190a95d580
KERNEL
cd framework
# Debian upstream/1.7.0. Avoid a moving branch on the unavailable original host.
rootfs=lib/functions/rootfs/rootfs-create.sh
mmdebstrap=1a704a9dbdd06dcca05f265a3453324333ee181a
sed -i -e "s|mmdebstrap_branch=\"branch:main\"|mmdebstrap_branch=\"commit:$mmdebstrap\"|" \
       -e 's|https://gitlab.mister-muffin.de/josch/mmdebstrap|https://salsa.debian.org/debian/mmdebstrap.git|' "$rootfs"
grep -F "mmdebstrap_branch=\"commit:$mmdebstrap\"" "$rootfs"
grep -F 'fetch_from_repo "https://salsa.debian.org/debian/mmdebstrap.git"' "$rootfs"
./compile.sh build BOARD=kickpi-k11c-v12 BRANCH=vendor RELEASE=resolute BETA=no VENDOR=Armbian-unofficial \
  BUILD_MINIMAL=no BUILD_DESKTOP=yes DESKTOP_ENVIRONMENT=kde-plasma DESKTOP_TIER=mid \
  KERNEL_CONFIGURE=no COMPRESS_OUTPUTIMAGE=sha ROOTFS_TYPE=ext4
