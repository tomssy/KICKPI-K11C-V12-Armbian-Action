#!/bin/bash
set -euo pipefail
shopt -s nullglob
files=(framework/output/images/*.img)
(( ${#files[@]} == 1 ))
mkdir output
python3 -B bsp_profile.py "${1:-fan-50}" >output/profile.txt
source output/profile.txt
img=output/K11C-V12-26.11.0-trunk-Resolute-Plasma-6.1.172-BSP-${BSP_VERSION}-${DTB_PROFILE}.img
mv "${files[0]}" "$img"
sgdisk -v "$img"
sfdisk -J "$img" | python3 -c 'import sys,json
p=json.load(sys.stdin)["partitiontable"]
assert p["label"]=="gpt" and p["sectorsize"]==512 and len(p["partitions"])==1 and p["partitions"][0]["start"]==32768'
loader=vendor/u-boot-rockchip.bin
echo "377762957c75eb4ee1c11d06cafff8bf7fa29206ef16973d29e7fd6d2c7c228e  $loader" | sha256sum -c -
dd if="$loader" of="$img" bs=32768 seek=1 conv=notrunc,fsync
cmp -n 9540608 -i 0:32768 "$loader" "$img"
loop=$(losetup -fP --show "$img")
mnt=$(mktemp -d)
trap 'mountpoint -q "$mnt" && umount "$mnt"; losetup -d "$loop"' EXIT
udevadm settle
dev=${loop}p1
# The framework rewrites sources after customize-image.sh. Set device mirrors
# on the final rootfs while keeping the runner's own mirrors unchanged.
mount "$dev" "$mnt"
sources="$mnt/etc/apt/sources.list.d"
system_sources=("$sources/ubuntu.sources" "$sources/armbian.sources")
for source in "${system_sources[@]}"; do
    [[ -f $source && ! -L $source ]] || { printf 'Invalid system source: %s\n' "$source" >&2; exit 1; }
done
sed -i 's|^URIs:.*|URIs: mirror+https://mirrors.cernet.edu.cn/api/apt/mirrorlist/ubuntu-ports|' "$sources/ubuntu.sources"
sed -i 's|^URIs:.*|URIs: https://mirrors.cernet.edu.cn/armbian|' "$sources/armbian.sources"
sed -i 's|http://github.armbian.com/configng|https://github.armbian.com/configng|g' "$sources/armbian-config.sources"
chown root:root "${system_sources[@]}"
chmod 0644 "${system_sources[@]}"
keyring=/usr/share/keyrings/armbian-archive-keyring.gpg
[[ -f "$mnt$keyring" && ! -L "$mnt$keyring" && $(stat -c '%h' "$mnt$keyring") == 1 ]]
echo "$ARMBIAN_KEYRING_SHA256  $mnt$keyring" | sha256sum -c -
chown root:root "$mnt$keyring"
chmod 0644 "$mnt$keyring"
umount "$mnt"
e2fsck -fn "$dev"
mount -o ro,noload "$dev" "$mnt"
grep -Fx "rootdev=UUID=$(blkid -s UUID -o value "$dev")" "$mnt/boot/armbianEnv.txt"
grep -Fx 'BOARD=kickpi-k11c-v12' "$mnt/etc/armbian-release"
grep -Fx 'OK 6.1.172-vendor-rk35xx' "$mnt/var/lib/k11c/status"
chroot "$mnt" python3 -c 'import sys;sys.path.insert(0,"/usr/lib/k11c");import bootset;bootset.verify(bootset.B,"6.1.172-vendor-rk35xx")'
chroot "$mnt" dpkg-query -W > output/packages.txt
while read -r hash deb; do
    name=${deb%%_*}
    version=${deb#*_}
    version=${version%_arm64.deb}
    grep -Fx "$name"$'\t'"$version" output/packages.txt
done < "bsp/$BSP_VERSION/SHA256SUMS"
for component in image dtb headers; do
    grep -Fx "linux-$component-vendor-rk35xx"$'\t'26.11.6 output/packages.txt
done
echo "64c351e3c700503a5a841bdea282183039c6cebc2679a49009c2b1275eab0631  $mnt/boot/vmlinuz-6.1.172-vendor-rk35xx" | sha256sum -c -
test ! -e "$mnt/opt/XingQi_Cube/XQ_APP_Device_Maintenance_Service"
test -z "$(find "$mnt/etc/systemd/system" "$mnt/usr/lib/systemd/system" -name 'XQ_APP_Device_Maintenance_Service*' -print -quit)"
echo 'PASS device maintenance App absent from image'
f=rk3566-kickpi-k11c-v12.dtb
echo "$DTB_SHA256  $mnt/boot/dtb-6.1.172-vendor-rk35xx/rockchip/$f" | sha256sum -c -
echo "$DTB_SHA256  $mnt/usr/lib/k11c/$f" | sha256sum -c -
if [[ $DTB_PROFILE != factory ]]; then
    echo "$FACTORY_SHA256  $mnt/usr/lib/k11c/factory/$f" | sha256sum -c -
fi
grep -Fx '../dtb-XQ/rk3566-kickpi-k11c-v12-XQ.dtb' "$mnt/usr/lib/k11c/dtb-xq-v1"
grep -Fx 'fdtfile=rockchip/rk3566-kickpi-k11c-v12.dtb' "$mnt/boot/armbianEnv.txt"
if [[ $DTB_PROFILE == fan-50 ]]; then
    dtb=/boot/dtb/rockchip/$f
    test "$(chroot "$mnt" fdtget -t s "$dtb" /gpio-fan compatible)" = gpio-fan
    test "$(chroot "$mnt" fdtget -t s "$dtb" /leds/fan status)" = disabled
    test "$(chroot "$mnt" fdtget -t u "$dtb" /thermal-zones/soc-thermal/trips/fan-50 temperature)" = 50000
    echo 'PASS fan-50 GPIO fan binding and thermal trip'
fi
cp "$mnt/boot/armbianEnv.txt" output/boot-config.txt
for source in "${system_sources[@]}"; do
    [[ -f $source && ! -L $source && $(stat -c '%u:%g %a' "$source") == '0:0 644' ]]
    printf 'PASS %s regular root:root 0644\n' "${source##*/}"
done
test "$(grep '^URIs:' "$sources/ubuntu.sources")" = \
    'URIs: mirror+https://mirrors.cernet.edu.cn/api/apt/mirrorlist/ubuntu-ports'
test "$(grep '^URIs:' "$sources/armbian.sources")" = 'URIs: https://mirrors.cernet.edu.cn/armbian'
[[ -f "$mnt$keyring" && ! -L "$mnt$keyring" && $(stat -c '%u:%g %a %h' "$mnt$keyring") == '0:0 644 1' ]]
echo "$ARMBIAN_KEYRING_SHA256  $mnt$keyring" | sha256sum -c -
test "$(readlink "$mnt/usr/share/keyrings/armbian.gpg")" = armbian-archive-keyring.gpg
for source in armbian armbian-config; do
    test "$(grep '^Signed-By:' "$sources/$source.sources")" = "Signed-By: $keyring"
done
echo 'PASS Armbian keyring root:root 0644, compatibility link and per-source Signed-By'
test -x "$mnt/usr/sbin/k11c-upgrade"
test -x "$mnt/usr/sbin/k11c-stock"
test ! -e "$mnt/var/lib/k11c-upgrade/phase"
for unit in recover trial; do
    test -L "$mnt/usr/lib/systemd/system/multi-user.target.wants/k11c-upgrade-$unit.service"
done
umount "$mnt"
losetup -d "$loop"
trap - EXIT
cd output
sha256sum *.img > SHA256SUMS
zstd -T4 -5 --rm *.img
zstd -t *.zst
sha256sum *.zst packages.txt profile.txt boot-config.txt >> SHA256SUMS
