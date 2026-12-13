# Provenance and licensing notes

This repository is a device port (BSD-2-Clause-Patent, see `LICENSE`). It
deliberately contains **no vendor or Apple binaries**. This file records what
is not here, where it comes from, and how the two derived data files in the
tree should be read.

## Not in this repository

| Input | Source | Handling |
|---|---|---|
| `kernelcache.release.ipad7`, `DeviceTree.j120ap.im4p`, the two `.trustcache` members | Apple IPSW pinned in `board.toml` | fetched by `./unixnu ipsw fetch` into the build cache, never committed |
| The handset's live device tree (`live.dtb`, `adb pull /sys/firmware/fdt`) | this OnePlus 8T | passed to `bootimg --dtb` from the build host, never committed |
| `Binaries/kebab/QcomPkg/Drivers/UsbInitDxe`, `UsbConfigDxe`, `UsbDeviceDxe` | extracted from the phone's own `xbl.img` | firmware only, not published |
| Qualcomm/OnePlus firmware partitions (xbl, abl, tz, hyp, modem, adsp, …) | the phone | never read into the repository |

`proprietary-files.txt` is the machine-readable form of the same table: relative
path, source, SHA-256 (or `not published`) and consumer.

## Derived data that is committed

| File | What it is | Why it is here |
|---|---|---|
| `dts/kebab.dts` | the board device tree this unit runs, decompiled from the phone's own DTB and edited for the port | the boot image must carry the phone's own tree: ABL refuses to hand the framebuffer over without `cont_splash_region@9c000000`. The file is hardware description (no executable code); vendor `qcom,`/`oplus,` properties are kept verbatim so the firmware and the ADT agree on addresses |
| the D22AP `/product` node (`--product-file`) | extracted from the donor IPSW's device tree, passed at build time | Apple product data is **not** committed: without the file the ADT emits a minimal OnePlus 8T product node, and its hash is recorded in `proprietary-files.txt` |

Both files are inputs to a build step, not redistributions of a kernel or a
firmware image.

## Firmware sources

The firmware checkout is `chizuki67889/uefi-kebab`, a fork of
`Project-Silicium/Mu-Silicium`. Vendor firmware blobs it may reference live in
upstream's `Binaries` submodule (`Project-Silicium/Device-Binaries`); this
device repository only pins the firmware tree and applies the kebab patches that
are recorded under `docs/patches/`.

## Apple material

`patches/xnu/` contains diffs against Apple's published open-source XNU tree
(APSL/BSD-2-Clause); no Apple binary is included. `board.toml` only names the
donor IPSW by URL and pins member hashes.
