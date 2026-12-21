"""Verify the published K11C BSP instead of regenerating package payloads."""
from pathlib import Path
import hashlib
import subprocess

root = Path(__file__).resolve().parents[1] / 'bsp/0.1.1'
manifest = (root / 'SHA256SUMS').read_bytes()
if hashlib.sha256(manifest).hexdigest() != 'da9179d3b8184facb29c1cc931d7eadf22e33675080ad1da378a61c4fcad908d':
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
