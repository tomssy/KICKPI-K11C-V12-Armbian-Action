"""Verify the published K11C BSP instead of regenerating package payloads."""
from pathlib import Path
import hashlib
import subprocess

root = Path(__file__).resolve().parents[1] / 'bsp/0.1.0'
manifest = (root / 'SHA256SUMS').read_bytes()
if hashlib.sha256(manifest).hexdigest() != '47ec0c513d2caf713a5698a9757e2413bd8f51de9b66797564af23d903793a26':
    raise ValueError('Unexpected BSP manifest')
for line in manifest.decode().splitlines():
    digest, name = line.split()
    deb = root / name
    if deb.is_symlink() or hashlib.sha256(deb.read_bytes()).hexdigest() != digest:
        raise ValueError(name)
    fields = [subprocess.check_output(['dpkg-deb', '-f', deb, f], text=True).strip()
              for f in ('Package', 'Version', 'Architecture')]
    if '_'.join(fields) + '.deb' != name:
        raise ValueError(fields)
    print('Verified', name)
if len(list(root.glob('*.deb'))) != 8:
    raise ValueError('Unexpected package count')
