#!/usr/bin/env python3
"""Prepare the kebab payload region before the firmware build.

The kebab firmware publishes the payload FAT image as a raw FDF region at
0x00300000, because a 64 MiB file cannot live inside an FV (the FFS size field
is 24 bits).  EDK II resolves that `FILE =` entry relative to the Mu-Silicium
workspace, so this preflight wraps the payload build output in the MBR disk
image PartitionDxe needs - KebabRamDisk hands the region over as a 512-byte
block device, and PartitionDxe only creates a child for an image with a
partition table - and writes it where the FDF looks for it.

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


def main():
    if not PAYLOAD.is_file():
        sys.exit(f'{PAYLOAD} is missing; "unixnu build payload" has to run before the firmware step')
    subprocess.run([sys.executable, str(TREE / 'scripts' / 'pack-payload-mbr.py'),
                    str(PAYLOAD), str(OUTPUT)], check=True)
    size = OUTPUT.stat().st_size
    region = 0x4300000
    if size > region:
        sys.exit(f'{OUTPUT} is {size:#x} bytes, larger than the {region:#x} byte FDF region')
    print(f'kebab payload region: {OUTPUT} ({size:#x} bytes, region {region:#x})')


if __name__ == '__main__':
    main()
