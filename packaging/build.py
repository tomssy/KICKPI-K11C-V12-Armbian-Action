#!/usr/bin/env python3
from pathlib import Path
import hashlib, shutil, subprocess, tempfile, os
here=Path(__file__).resolve().parent
base=here.parent
os.chdir(base)
stock=base/'vendor'
ver='0.2.0~rc1'
def version(name): return ver
out=base/'build'/('bsp-'+ver)
out.mkdir(parents=True,exist_ok=True)
tree=Path(tempfile.mkdtemp(dir=out.parent))
pkgs=[]
def put(path,data,mode=0o644):
    p=pkg/path
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data if isinstance(data,bytes) else data.encode())
    p.chmod(mode)
def start(name,deps,description):
    global pkg
    name='k11c-'+name
    pkgs.append(name)
    pkg=tree/name
    put('DEBIAN/control',f"""Package: {name}
Version: {version(pkg.name)}
Architecture: arm64
Section: kernel
Priority: optional
Maintainer: K11C BSP <codex@localhost>
Depends: {deps}
Description: KICKPI K11C V1.2 {description}
""")
def finish():
    put('DEBIAN/preinst',"""#!/bin/sh
set -e
grep -qx 'BOARD=kickpi-k11c-v12' /etc/armbian-release || {
    echo 'K11C V12 BSP: unexpected target board' >&2
    exit 1
}
""",0o755)
    configs=sorted('/'+str(p.relative_to(pkg)) for p in (pkg/'etc').rglob('*') if p.is_file())
    if configs: put('DEBIAN/conffiles',''.join(x+'\n' for x in configs))
    subprocess.run(['dpkg-deb','--root-owner-group','-Zxz','-z3','--build',pkg,out/f'{pkg.name}_{ver}_arm64.deb'],check=True)
def hashed(files,key):
    entries=[]
    for src,dst in files:
        b=(stock/src).read_bytes()
        digest=hashlib.sha256(b).hexdigest()
        if known[src]!=digest: raise ValueError(src)
        put(dst,b)
        entries.append(digest+'  '+dst+'\n')
    put('usr/lib/k11c/'+key+'.sha256',''.join(entries))
known={}
for manifest in ['vendor.sha256']:
    for line in Path(manifest).read_text().splitlines():
        h,p=line.split()
        known[p]=h
start('dtb','linux-dtb-vendor-rk35xx, bash, coreutils','vendor device tree')
f='rk3566-kickpi-k11c-v12.dtb'
hashed([('boot/dtb-6.1.115-vendor-rk35xx/rockchip/'+f,'usr/lib/k11c/'+f)],'dtb')
put('usr/lib/k11c/deploy-dtb',(here/'deploy-dtb').read_bytes(),0o755)
put('DEBIAN/postinst','#!/bin/sh\nset -e\n/usr/lib/k11c/deploy-dtb\n',0o755)
put('DEBIAN/triggers','interest-noawait /boot\n')
finish()
start('swt6621s-firmware','coreutils','V12 SDIO and Bluetooth firmware')
hashed([(p,'usr/lib/firmware/k11c-v12/'+Path(p).name) for p in known if p.startswith('lib/firmware/')],'firmware')
finish()
start('audio','alsa-ucm-conf','RK809 UCM2 profile and sound device names')
hashed([(p,p) for p in known if 'rockchip-rk809/' in p],'audio')
rule='etc/udev/rules.d/90-naming-audios.rules'
hashed_rule=(stock/rule).read_bytes()
if hashlib.sha256(hashed_rule).hexdigest()!=known[rule]: raise ValueError(rule)
put('etc/udev/rules.d/90-k11c-audio.rules',hashed_rule)
finish()
for name,src,v in [('maxio','ethernet/maxio','1.8.1.1-k11c2'),('swt6621s','wifi/swt6621s','2026.10.27-k11c2')]:
    m='k11c-'+name
    deps='dkms, linux-headers-vendor-rk35xx, kmod'
    if name=='swt6621s': deps+=', iw, bluez, perl, k11c-swt6621s-firmware (= '+version('k11c-swt6621s-firmware')+')'
    start(name+'-dkms',deps,name+' external drivers')
    shutil.copytree(src,pkg/'usr/src'/f'{m}-{v}')
    if name=='swt6621s':
        for d,ext in [('modprobe','conf'),('modules-load','modules')]:
            put('etc/'+d+'.d/'+m+'.conf',Path('wifi/config/'+m+'.'+ext).read_bytes())
        rule='etc/udev/rules.d/10-wifi-disable-powermanagement.rules'
        b=(stock/rule).read_bytes()
        if hashlib.sha256(b).hexdigest()!=known[rule]: raise ValueError(rule)
        put('etc/udev/rules.d/10-k11c-wifi.rules',b)
    put('DEBIAN/postinst',f"""#!/bin/sh
set -eu
if [ ! -L /var/lib/dkms/{m}/{v}/source ]; then dkms add {m}/{v}; fi
dpkg-trigger --no-await k11c-bsp-check
""",0o755)
    put('DEBIAN/prerm',f"""#!/bin/sh
set -eu
case "$1" in remove|upgrade|deconfigure)
if [ -L /var/lib/dkms/{m}/{v}/source ]; then dkms remove {m}/{v} --all; fi;;
esac
""",0o755)
    finish()
def exact(): return ', '.join(p+' (= '+version(p)+')' for p in pkgs)
start('kernel-hooks',exact()+', linux-image-vendor-rk35xx, diffutils, util-linux, initramfs-tools, python3, u-boot-tools, gzip, binutils','kernel and headers update checks')
boot=(base/'migration/bootset.py').read_bytes()
put('usr/lib/k11c/bootset.py',boot,0o755)
put('usr/lib/k11c/check-module-layout',(here/'check-module-layout').read_bytes(),0o755)
put('usr/lib/k11c/radio-retry',(here/'radio-retry').read_bytes(),0o755)
unit='k11c-radio-retry.service'
put('usr/lib/systemd/system/'+unit,(here/unit).read_bytes())
wants=pkg/'usr/lib/systemd/system/multi-user.target.wants'
wants.mkdir(parents=True,exist_ok=True)
(wants/unit).symlink_to('../'+unit)
put('usr/lib/k11c/check',(here/'check').read_bytes(),0o755)
for d in ['postinst','header_postinst']:
    put('etc/kernel/'+d+'.d/zz-k11c',(here/'hook').read_bytes(),0o755)
put('usr/share/initramfs-tools/hooks/k11c-maxio',(here/'initramfs').read_bytes(),0o755)
put('DEBIAN/postinst','#!/bin/sh\nset -e\n/usr/lib/k11c/check\n',0o755)
put('DEBIAN/triggers',''.join('interest-noawait '+p+'\n' for p in ['/boot','/usr/src','/lib/modules','/usr/lib/modules','k11c-bsp-check']))
finish()
if True:
    start('audio-policy','k11c-audio (= '+version('k11c-audio')+'), bash, alsa-utils, systemd','RK809 mixer policy for Armbian')
    put('usr/lib/k11c/audio/optimize.bash',(base/'audio/optimize.bash').read_bytes())
    put('usr/lib/systemd/system/armbian-hardware-optimize.service.d/50-k11c-rk809.conf',
        (base/'audio/50-k11c-rk809.conf').read_bytes())
    finish()
start('bsp',exact(),'board support metapackage')
finish()
with (out/'SHA256SUMS').open('w') as f:
    subprocess.run(['sha256sum']+sorted(p.name for p in out.glob('*.deb')),cwd=out,stdout=f,check=True)
print(out)
# Keep the temporary control trees outside the local APT repository.
with (out/'Packages').open('w') as index:
    subprocess.run(['dpkg-scanpackages','.','/dev/null'],cwd=out,stdout=index,check=True)
