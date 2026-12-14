#!/usr/bin/env python3
"""Apply the kebab DarwinBoot load-address patch before the firmware build.

The kebab kernel must be placed at the base of DRAM; DarwinBoot's generic
lowest fit lands in low memory and the kernel faults during relocation.
docs/patches/darwinboot-kebab.patch carries that change for the UniXNU
component checkout, and this script applies it (idempotently) before the
firmware build compiles DarwinBoot.

The payload no longer needs preparing here: it travels as the boot image's
Android ramdisk and UniXNURamDiskDxe publishes it from the firmware FDT's
/chosen/linux,initrd-start range.

Invoked by `unixnu build firmware` through board.toml `[firmware] preflight`,
with the working directory set to the build tree and UNIXNU_UEFI naming the
firmware checkout.
"""
import os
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
    ensure_darwinboot()


if __name__ == '__main__':
    main()
