#!/usr/bin/env python3
"""Stage the kebab firmware device tree and apply the DarwinBoot load-address patch.

The boot image carries the phone's own live device tree: the full tree ABL and the
UEFI firmware consume (DRAM map, reserved-memory regions, splash reservation).
The minimal format-2 hardware tree (device_tree.source) only feeds the common ADT
generator. The live dump stays with the other proprietary inputs in the device
repository cache (.cache/firmware/live.dtb, listed in proprietary-files.txt); this
script checks its SHA-256 and copies it to the path [bootimg] dtb names before the
boot image is packed.

The kebab kernel must be placed at the base of DRAM; DarwinBoot's generic lowest
fit lands in low memory and the kernel faults during relocation.
docs/patches/darwinboot-kebab.patch carries that change for the DarwinBoot
component checkout, and this script applies it (idempotently) before the
firmware build compiles DarwinBoot.

The payload travels as the boot image's Android ramdisk and UniXNURamDiskDxe
publishes it from the firmware FDT's /chosen/linux,initrd-start range.

Invoked by `unixnu build firmware` through board.toml `[firmware] preflight`,
with the working directory set to the build tree and UNIXNU_UEFI naming the
firmware checkout.
"""
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
UEFI = Path(os.environ['UNIXNU_UEFI']).resolve()
# Device repository: UNIXNU_DEVICE when the framework provides it, else the
# device package linked into the tree as kits/<kit>.
DEVICE = Path(os.environ['UNIXNU_DEVICE']).resolve() if os.environ.get('UNIXNU_DEVICE') else (TREE / 'kits' / 'kebab').resolve().parent
DARWINBOOT = TREE / 'drivers' / 'DarwinBoot'
DARWINBOOT_PATCH = DEVICE / 'docs' / 'patches' / 'darwinboot-kebab.patch'
# The phone's own live device tree; proprietary-files.txt pins the same hash.
LIVE_DTB = TREE / '.cache' / 'firmware' / 'live.dtb'
LIVE_DTB_SHA256 = '8ba6ed34b8396102eac4d95769c56317aece50cf95b69cd3d98aa8353b27f293'


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def ensure_firmware_dtb():
    """Copy the live device tree to the boot image's firmware FDT ([bootimg] dtb)."""
    import tomllib
    board = tomllib.loads((DEVICE / 'board.toml').read_text())
    target = (TREE / board['bootimg']['dtb']).resolve()
    if not LIVE_DTB.is_file():
        sys.exit(f'{LIVE_DTB} is missing: copy the phone\'s live device tree (adb pull /sys/firmware/fdt) there; proprietary-files.txt lists it')
    digest = sha256(LIVE_DTB)
    if digest != LIVE_DTB_SHA256:
        sys.exit(f'{LIVE_DTB} is not the kebab live tree (sha256 {digest}, expected {LIVE_DTB_SHA256})')
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_file() or sha256(target) != digest:
        shutil.copyfile(LIVE_DTB, target)
    print(f'firmware DTB: {target} from live.dtb (sha256 {digest})')


def git_apply(args):
    return subprocess.run(['git', '-C', str(DARWINBOOT), 'apply', *args], capture_output=True, text=True)


def ensure_darwinboot():
    """Apply the kebab DarwinBoot load-address patch to the component checkout."""
    if not DARWINBOOT_PATCH.is_file():
        sys.exit(f'{DARWINBOOT_PATCH} is missing')
    applied = git_apply(['--reverse', '--check', str(DARWINBOOT_PATCH)])
    if applied.returncode == 0:
        print(f'DarwinBoot patch already applied: {DARWINBOOT_PATCH.name}')
        return
    check = git_apply(['--check', str(DARWINBOOT_PATCH)])
    if check.returncode != 0:
        sys.exit(f'{DARWINBOOT_PATCH.name} does not apply to {DARWINBOOT}:\n{check.stderr}')
    git_apply([str(DARWINBOOT_PATCH)])
    print(f'DarwinBoot patch applied: {DARWINBOOT_PATCH.name}')


def main():
    ensure_firmware_dtb()
    ensure_darwinboot()


if __name__ == '__main__':
    main()