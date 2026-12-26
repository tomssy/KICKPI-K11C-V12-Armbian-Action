"""Read-only K11C V12 image acceptance. Requires dissect.extfs==3.15."""
import hashlib
import stat
import struct
import sys
import zlib
from pathlib import Path
from bsp_profile import ARMBIAN_KEYRING_SHA256, DEFAULT_PROFILE, FACTORY, profile
from dissect.extfs import ExtFS
from dissect.util.stream import RangeStream

def check(ok, name):
    if not ok:
        raise ValueError(name)
    print('PASS', name)

def verify(path, choice):
    _, expected_dtb, files = profile(choice)
    length = path.stat().st_size
    check(length % 512 == 0 and 0 < length < 30 * 1024**3, "raw image length")
    last = length // 512 - 1
    with path.open("rb") as f:
        tables = []
        for index, other in [(1, last), (last, 1)]:
            f.seek(index * 512)
            b = bytearray(f.read(92))
            crc, = struct.unpack_from("<I", b, 16)
            b[16:20] = bytes(4)
            check(b[:8] == b"EFI PART" and zlib.crc32(b) == crc and
                  struct.unpack_from("<QQ", b, 24) == (index, other), f"GPT {index}")
            offset, count, size, expected = struct.unpack_from("<QIII", b, 72)
            check(size == 128 and 0 < count <= 248, "GPT entry size/count")
            f.seek(offset * 512)
            table = f.read(count * size)
            check(zlib.crc32(table) == expected and not any(table[size:]), "single partition CRC")
            tables.append(table)
        start, end = struct.unpack_from("<QQ", tables[0], 32)
        check(tables[0] == tables[1] and start == 32768 and start < end <= last - 33, "16 MiB root offset")
        f.seek(32768)
        check(hashlib.sha256(f.read(9540608)).hexdigest() ==
              "377762957c75eb4ee1c11d06cafff8bf7fa29206ef16973d29e7fd6d2c7c228e", "factory DDR / SPL / U-Boot")
        fs = ExtFS(RangeStream(f, start*512, (end-start+1)*512))
        def data(filename):
            return fs.get("/"+filename).open().read()
        check(b"BOARD=kickpi-k11c-v12" in data("etc/armbian-release").splitlines(), "board")
        kernel = "6.1.172-vendor-rk35xx"
        check(data("var/lib/k11c/status").decode().strip() == "OK "+kernel, "BSP status")
        check(hashlib.sha256(data("boot/vmlinuz-"+kernel)).hexdigest() ==
              "64c351e3c700503a5a841bdea282183039c6cebc2679a49009c2b1275eab0631", "kernel")
        dt = 'rockchip/rk3566-kickpi-k11c-v12.dtb'
        check(hashlib.sha256(data("boot/dtb-"+kernel+"/"+dt)).hexdigest() ==
              expected_dtb, "DTB")
        if choice != 'factory':
            check(hashlib.sha256(data("usr/lib/k11c/factory/"+dt.split("/")[-1])).hexdigest() ==
                  FACTORY, "factory fallback")
        for directory in ("/etc/systemd/system", "/usr/lib/systemd/system"):
            check(not any(name.startswith("XQ_APP_Device_Maintenance_Service")
                          for name in fs.get(directory).listdir()), "no maintenance units in " + directory)
        has_app = ("XingQi_Cube" in fs.get("/opt").listdir() and
                   "XQ_APP_Device_Maintenance_Service" in fs.get("/opt/XingQi_Cube").listdir())
        check(not has_app, "no maintenance App installation")
        env = data("boot/armbianEnv.txt").decode().splitlines()
        check([line for line in env if line.startswith("fdtfile=")] == ["fdtfile="+dt], "fdtfile")
        check(data("usr/lib/k11c/dtb-xq-v1").strip() ==
              b"../dtb-XQ/rk3566-kickpi-k11c-v12-XQ.dtb", "dtb-xq-v1")
        check(data("usr/lib/k11c/"+dt.split("/")[-1]) == data("boot/dtb-"+kernel+"/"+dt), "BSP stock DTB")
        for source, uri in [("ubuntu", "mirror+https://mirrors.cernet.edu.cn/api/apt/mirrorlist/ubuntu-ports"),
                            ("armbian", "https://mirrors.cernet.edu.cn/armbian")]:
            entry = fs.get("/etc/apt/sources.list.d/"+source+".sources")
            inode = entry.inode
            check(stat.S_ISREG(inode.i_mode) and stat.S_IMODE(inode.i_mode) == 0o644 and
                  not any((inode.i_uid, inode.i_uid_high, inode.i_gid, inode.i_gid_high)),
                  source+".sources regular root:root 0644")
            with entry.open() as source_file:
                lines = source_file.read().decode().splitlines()
            check([line for line in lines if line.startswith("URIs:")] == ["URIs: "+uri],
                  source+" MirrorZ")
        keyring = "/usr/share/keyrings/armbian-archive-keyring.gpg"
        entry = fs.get(keyring)
        inode = entry.inode
        check(stat.S_ISREG(inode.i_mode), "Armbian keyring regular file")
        with entry.open() as keyring_file:
            digest = hashlib.file_digest(keyring_file, "sha256").hexdigest()
        check(digest == ARMBIAN_KEYRING_SHA256, "official Armbian keyring digest")
        check(stat.S_IMODE(inode.i_mode) == 0o644 and inode.i_links_count == 1 and
              not any((inode.i_uid, inode.i_uid_high, inode.i_gid, inode.i_gid_high)),
              "Armbian keyring regular root:root 0644, one link")
        check(fs.get("/usr/share/keyrings/armbian.gpg").link == "armbian-archive-keyring.gpg",
              "Armbian keyring compatibility link")
        for source in ("armbian", "armbian-config"):
            lines = data("etc/apt/sources.list.d/"+source+".sources").decode().splitlines()
            check([line for line in lines if line.startswith("Signed-By:")] == ["Signed-By: "+keyring],
                  source+".sources Signed-By")
        import uuid
        f.seek(start*512+1024+104)
        root_uuid = str(uuid.UUID(bytes=f.read(16)))
        check("rootdev=UUID="+root_uuid in env and
              ("UUID="+root_uuid+" / ext4").encode() in data("etc/fstab"), "root UUID and fstab")
        for link, target in [("Image","vmlinuz"), ("dtb","dtb"), ("initrd.img","initrd.img"), ("uInitrd","uInitrd")]:
            check(fs.get("/boot/"+link).link == target+"-"+kernel, "boot link "+link)
        def payload(name, kind):
            b = data("boot/"+name)
            magic, hcrc, _, size, _, _, crc, _, _, typ, _ = struct.unpack(">7I4B", b[:32])
            check(magic == 0x27051956 and kind == typ and size == len(b)-64 and
                  zlib.crc32(b[:4]+bytes(4)+b[8:64]) == hcrc and zlib.crc32(b[64:]) == crc, name+" CRCs")
            return b[64:]
        check(payload("uInitrd-"+kernel, 3) == data("boot/initrd.img-"+kernel), "uInitrd matches initrd")
        check(payload("boot.scr", 6)[8:] == data("boot/boot.cmd"), "boot script")
        modules = fs.get("/usr/lib/modules/"+kernel+"/updates/dkms").listdir()
        for module in ["maxio", "skw_sdio_lite", "swt6621s_wifi", "skwbt"]:
            check(any(x.startswith(module+".ko") for x in modules), "DKMS "+module)
        packages = {}
        for block in data("var/lib/dpkg/status").decode().split("\n\n"):
            fields = dict(line.split(": ",1) for line in block.splitlines() if ": " in line and not line.startswith(" "))
            if fields.get("Status", "").endswith(" ok installed"):
                packages[fields["Package"]] = fields
        for name in ["plasma-desktop","kwin-wayland","sddm","k11c-bsp","k11c-audio-policy","pipewire","wireplumber"]:
            check(name in packages, name+" "+packages.get(name,{}).get("Version","missing"))
        for deb in files:
            name, version, _ = deb.split('_')
            check(packages[name]['Version'] == version, name+' '+version)
        for script in ('upgrade.py', 'trial.py', 'rollback_dkms.py', 'migrate.py'):
            check(data('usr/lib/k11c/'+script), script)
        for part in ["image","headers","dtb"]:
            name = "linux-"+part+"-vendor-rk35xx"
            check(packages[name]["Version"] == "26.11.6", name+" "+packages[name]["Status"])
        for manifest in ["audio","firmware"]:
            for line in data("usr/lib/k11c/"+manifest+".sha256").decode().splitlines():
                h,p = line.split()
                check(hashlib.sha256(data(p)).hexdigest() == h, p)
        print("Static checks only. Real eMMC boot and device validation required.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else DEFAULT_PROFILE)
