#!/usr/bin/python3
"""Build or verify one K11C V12 boot set. Never write U-Boot or the partition table."""
from pathlib import Path
import os, re, struct, sys, subprocess as sp, tempfile, zlib

B=Path('/boot')
F='rk3566-kickpi-k11c-v12.dtb'
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def run(*args):
    sp.run(args,check=True)
def write(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
        f.flush()
        os.fchmod(f.fileno(),0o644)
        os.fsync(f.fileno())
    os.replace(f.name,path)
    syncdir(path.parent)
def syncdir(path):
    fd=os.open(path,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
def link(name,target):
    with tempfile.TemporaryDirectory(dir=B) as d:
        p=Path(d)/'link'
        p.symlink_to(target)
        os.replace(p,B/name)
    syncdir(B)
def legacy(path,kind):
    b=path.read_bytes()
    h=b[:64]
    magic,hcrc,_,size,_,_,crc,system,arch,typ,comp=struct.unpack('>7I4B',h[:32])
    require(magic==0x27051956 and system==5 and typ==kind and
            (arch,comp)==({3:(22,1),6:(2,0)}[kind]),'bad U-Boot header '+str(path))
    require(zlib.crc32(h[:4]+bytes(4)+h[8:])==hcrc and size==len(b)-64 and
            zlib.crc32(b[64:])==crc,'bad U-Boot CRC '+str(path))
    return b[64:]
def verify(d,k,stock=False):
    require((d/'Image').read_bytes()[56:60]==b'ARM\x64','not an arm64 Image')
    require((d/'Image').resolve()==(d/('vmlinuz-'+k)).resolve(),'Image link')
    require((d/'dtb').resolve()==(d/('dtb-'+k)).resolve(),'dtb link')
    require((d/'uInitrd').resolve()==(d/('uInitrd-'+k)).resolve(),'uInitrd link')
    require((d/'initrd.img').resolve()==(d/('initrd.img-'+k)).resolve(),'initrd link')
    require(legacy(d/'uInitrd',3)==(d/'initrd.img').read_bytes(),'initrd payload')
    cmd=(d/'boot.cmd').read_bytes()
    guard=b'setenv prefix "${prefix}k11c-stock/"\n'+cmd
    vendor_guard=b'setenv prefix "${prefix}k11c-115/"\n'+cmd
    require(legacy(d/'boot.scr',6)[8:] in ([cmd] if stock else [cmd,guard,vendor_guard]),'boot script mismatch')
    require(('fdtfile=rockchip/'+F) in (d/'armbianEnv.txt').read_text().splitlines(),'fdtfile')
    import hashlib
    require(hashlib.sha256((d/'dtb/rockchip'/F).read_bytes()).hexdigest()=='37145cdca4773fd77524099db5bad83c4966df55663c975cd646e534ae85ffde','wrong V12 DTB')
    inspect(d/'initrd.img',k,stock)
    print('Verified ARM64 Image + DTB + initrd + uInitrd + boot.scr',k,flush=True)
def inspect(path,k,stock=False):
    names=sp.check_output(['lsinitramfs',path],text=True).splitlines()
    require('init' in names,'missing init')
    versions={m[1] for n in names if (m:=re.search(r'lib/modules/([^/]+)/',n))}
    require(versions=={k},'unexpected initrd modules '+repr(versions))
    if not stock: require(any('/maxio.ko' in n for n in names),'missing early Maxio')
def rebuild(k):
    require(re.fullmatch(r'6\.1\.\d+-vendor-rk35xx',k),'kernel family')
    require((B/'Image').resolve()==B/('vmlinuz-'+k),'wrong active Image')
    cfg=(B/('config-'+k)).read_text().splitlines()
    for key in ['BLK_DEV_INITRD','RD_GZIP','EXT4_FS','MMC_BLOCK','MMC_SDHCI_OF_DWCMSHC','MMC_DW_ROCKCHIP']:
        require('CONFIG_'+key+'=y' in cfg,'missing '+key)
    with tempfile.TemporaryDirectory(dir=B) as tmp:
        i=Path(tmp)/('initrd.img-'+k)
        u=Path(tmp)/('uInitrd-'+k)
        run('mkinitramfs','-c','gzip','-o',i,k)
        inspect(i,k)
        run('gzip','-t',i)
        run('mkimage','-A','arm64','-O','linux','-T','ramdisk','-C','gzip','-n','uInitrd','-d',i,u)
        require(legacy(u,3)==i.read_bytes(),'mkimage mismatch')
        for f in (i,u):
            with f.open('rb') as fd: os.fsync(fd.fileno())
            os.replace(f,B/f.name)
        link('initrd.img',i.name)
        link('uInitrd',u.name)
    verify(B,k)
if __name__=='__main__':
    rebuild(sys.argv[1])
