#!/usr/bin/env python3
"""Prepare the kebab firmware build.

Two things have to exist before EDK II runs:

1. The payload region.  kebab.fdf publishes the 64 MiB payload FAT image as a
   raw region at 0x00300000 (a file inside an FV is impossible: the FFS size
   field is 24 bits).  EDK II resolves that `FILE =` entry relative to the
   Mu-Silicium workspace, so this script wraps the payload build output in the
   MBR disk image KebabRamDisk needs - PartitionDxe only creates a child for an
   image with a partition table - and writes it where the FDF looks for it.

2. The DarwinBoot load-address fix.  The kebab kernel must be placed at the
   base of DRAM; DarwinBoot's generic lowest fit lands in low memory and the
   kernel faults during relocation.  docs/patches/darwinboot-kebab.patch
   carries that change for the UniXNU component checkout, and this script
   applies it (idempotently) before the firmware build compiles DarwinBoot.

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
PAYLOAD = TREE.parent / 'payload' / 'payload.img'
OUTPUT = UEFI / 'kebab-payload-mbr.img'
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


def payload_region():
    if not PAYLOAD.is_file():
        sys.exit(f'{PAYLOAD} is missing; "unixnu build payload" has to run before the firmware step')
    subprocess.run([sys.executable, str(TREE / 'scripts' / 'pack-payload-mbr.py'),
                    str(PAYLOAD), str(OUTPUT)], check=True)
    size = OUTPUT.stat().st_size
    region = 0x4300000
    if size > region:
        sys.exit(f'{OUTPUT} is {size:#x} bytes, larger than the {region:#x} byte FDF region')
    print(f'kebab payload region: {OUTPUT} ({size:#x} bytes, region {region:#x})')


def main():
    ensure_darwinboot()
    payload_region()


if __name__ == '__main__':
    main()
