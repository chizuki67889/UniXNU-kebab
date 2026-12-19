# Provenance and licensing notes

This repository is a device port (BSD-2-Clause-Patent, see `LICENSE`). It
deliberately contains **no vendor or Apple binaries**. This file records what
is not here, where it comes from, and how the two derived data files in the
tree should be read.

## Not in this repository

| Input | Source | Handling |
|---|---|---|
| `kernelcache.release.ipad7`, `DeviceTree.j120ap.im4p`, the two `.trustcache` members | Apple IPSW pinned in `board.toml` | fetched by `./unixnu ipsw fetch` into the build cache, never committed |
| The handset's live device tree (`live.dtb`, `adb pull /sys/firmware/fdt`) | this OnePlus 8T | kept in the proprietary cache at `.cache/firmware/live.dtb`; the firmware preflight checks its SHA-256 and copies it to the boot image firmware FDT; also the source of the SM8250 and kebab DTS values |
| `Binaries/kebab/QcomPkg/Drivers/UsbInitDxe`, `UsbConfigDxe`, `UsbDeviceDxe` | extracted from the phone's own `xbl.img` | firmware only, not published |
| Qualcomm/OnePlus firmware partitions (xbl, abl, tz, hyp, modem, adsp, …) | the phone | never read into the repository |

`proprietary-files.txt` is the machine-readable form of the same table: relative
path, source, SHA-256 (or `not published`) and consumer.

## Derived data that is committed

| File | What it is | Why it is here |
|---|---|---|
| `dts/kebab.dts` | the format-2 board/ADT tree: the shared SM8250 nodes (from `UniXNU-sm8250-common/dts/sm8250.dtsi`, itself derived from the phone's own DTB and ACPI MADT) plus the board memory window and `cont_splash_region@9c000000` | source for the common ADT generator; the boot image carries the phone's live tree instead (the preflight copies `.cache/firmware/live.dtb`), since the minimal tree is not a firmware tree. The file is hardware description (no executable code) |
| Apple product identity | the OS profile `[adt.product]` tables and the board `[adt.product]` overrides | Apple product data is **not** committed: the profile supplies the identity the OS image expects and the board overrides the product name and model |

Both files are inputs to a build step, not redistributions of a kernel or a
firmware image.

## Firmware sources

The firmware checkout is `chizuki67889/uefi-kebab`, a fork of
`Project-Silicium/Mu-Silicium`. Vendor firmware blobs it may reference live in
upstream's `Binaries` submodule (`Project-Silicium/Device-Binaries`); this
device repository only pins the firmware tree and applies the kebab patches that
are recorded under `docs/patches/`. `QcomUfsDxe` in the firmware fork is adapted
from [`GFander/kebab-UEFI`](https://github.com/GFander/kebab-UEFI) under
BSD-2-Clause-Patent; the EDK2 `UfsPassThruDxe`/`ScsiBusDxe`/`ScsiDiskDxe`
components come from Mu_Basecore, and the vendor
`Binaries/kebab/QcomPkg/Drivers/UFSDxe` is disabled by the kebab platform.

## Apple material

`patches/xnu/` contains diffs against Apple's published open-source XNU tree
(APSL/BSD-2-Clause); no Apple binary is included. `board.toml` only names the
donor IPSW by URL and pins member hashes.
