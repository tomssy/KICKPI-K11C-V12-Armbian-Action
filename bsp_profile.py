"""Shared image inputs for staging, final checks and offline verification."""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FACTORY = '37145cdca4773fd77524099db5bad83c4966df55663c975cd646e534ae85ffde'
# The pinned Armbian framework and the official APT endpoint ship this same keyring.
ARMBIAN_KEYRING_SHA256 = '9d0ab1676008004f1ee0bfc0f99a6043544d8bb6df3d949f9bd30066246f9095'
DEFAULT_PROFILE = 'fan-50'
PROFILES = {
    'fan-50': ('0.1.3', '5888f6f63c322843747a9a74d65360439bbdc4db9b1175c2df692e23e24bda98',
               'c4703d824ce2fda375404844b8bea7e4cc4f64784995c7370756ffbdd84649e3'),
    'display-opp': ('0.1.2', 'd32b43d0db5c379f5ed1f91643937205435dd673d0ee988967e376795c85e504',
                    'd664b3a56e3ac0ef7408191f4b54920d9b16f433e69edae32800551112d95147'),
    'factory': ('0.1.1', FACTORY,
                'da9179d3b8184facb29c1cc931d7eadf22e33675080ad1da378a61c4fcad908d'),
}


def profile(name):
    if name not in PROFILES:
        raise ValueError('Select one of: ' + ', '.join(PROFILES))
    version, dtb, expected = PROFILES[name]
    manifest = (ROOT / 'bsp' / version / 'SHA256SUMS').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != expected:
        raise ValueError('Unexpected BSP manifest')
    files = {deb: digest for digest, deb in (line.split() for line in manifest.decode().splitlines())}
    if len(files) != 8:
        raise ValueError('Expected eight packages')
    return version, dtb, files


if __name__ == '__main__':
    name, = sys.argv[1:]
    version, digest, _ = profile(name)
    print('DTB_PROFILE=' + name)
    print('BSP_VERSION=' + version)
    print('DTB_SHA256=' + digest)
    print('FACTORY_SHA256=' + FACTORY)
    print('ARMBIAN_KEYRING_SHA256=' + ARMBIAN_KEYRING_SHA256)
