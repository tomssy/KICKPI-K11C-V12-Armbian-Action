"""Stage only the eight authenticated inputs of the requested image."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bsp_profile import ROOT, profile


def stage(name, overlay):
    version, _, files = profile(name)
    if any(overlay.glob('k11c-*.deb')):
        raise ValueError('Stale BSP packages in overlay')
    with tempfile.TemporaryDirectory() as tmp:
        for filename, expected in files.items():
            src = ROOT / 'bsp/0.1.1' / filename
            if version != '0.1.1' and filename.endswith(f'_{version}_arm64.deb'):
                src = Path(tmp) / filename
                url = ('https://github.com/tomssy/KICKPI-K11C-V12-Armbian-Action/'
                       f'releases/download/k11c-bsp-{version}/{filename}')
                subprocess.run(['curl', '-fsSL', '--retry', '3', '--max-time', '120',
                                '--proto', '=https', '-o', src, url], check=True)
            if src.is_symlink() or hashlib.sha256(src.read_bytes()).hexdigest() != expected:
                raise ValueError(filename)
            fields = [subprocess.check_output(['dpkg-deb', '-f', src, field], text=True).strip()
                      for field in ('Package', 'Version', 'Architecture')]
            if '_'.join(fields) + '.deb' != filename:
                raise ValueError(fields)
            shutil.copyfile(src, overlay / filename)
            print('Verified', filename)


if __name__ == '__main__':
    choice, target = sys.argv[1:]
    stage(choice, Path(target))
