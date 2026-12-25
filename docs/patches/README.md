# Local patches

The trees these patch are upstream repositories or their submodules, which this
device repository must not modify, so the changes are kept here as patches and
applied by the pipeline or by hand with `git apply` from the root of the target
repository.

| Patch | Applies to | Purpose |
| --- | --- | --- |
| `darwinboot-kebab.patch` | `drivers/DarwinBoot` (UniXNU component, pinned at `28bf7ae` by upstream main) | kebab load-address fix: `AllocateWindow` prefers the base of DRAM and skips memory below `0x40000000`, and `ExitBootServices` retries 16 times. The generic lowest fit lands at `0x7D000` and the kernel faults during relocation. Upstream now retries `GetMap` 16 times and offers the memory-window floor for macOS 27 profiles; the iPadOS 17 profile has no excluded-range window, so the kebab patch stays. Applied (idempotently) by `scripts/kebab-firmware-preflight.py` before the firmware build; it still applies cleanly to the `28bf7ae` pin |
| `mu-basecore-kebab.patch` | the `{edk2}` (Mu_Basecore) feed checkout, pinned to `e6a6ed8` by the device `feeds.toml` | kebab boot fixes in the DXE core: the ExitBootServices notification guard (`Event.c`; the group-event filter is upstream now), the EBS checkpoint marks (`DxeMain.c`), `LockCapsuleInterface` returning early because that handler hangs here (`CapsuleService.c`), and `RamDisk.asl` dropped from the RamDiskDxe INF because `iasl` is unavailable. The 2026-12-20 `[KUFSERR]`/`[KUFSOK]` UfsPassThru diagnostics were removed when the UEFI UFS stack left the build. Applied by `board.toml` `[firmware] patches` from `Resources/MuPatches/mu-basecore-kebab.patch` in `uefi-kebab`, and reverted after the build |
| `unixnu-bootimg-dtb.patch` | `scripts/unixnu/bootimg.py` in the UniXNU checkout | passes `--dtb` for header version 2 images: the OnePlus 8T ABL rejects an image whose dtb field is empty ("DTB image must not be empty"). Upstream main only appends the tree to the kernel, so this one is applied by hand to the build checkout; rebased to upstream main `6a8a363` (still applies to current `ccd2dc1`; the local Linux fork already carries it) and scoped to header version 2 with `append_dtb` |
| `mu-silicium-kebab.patch` | Mu-Silicium | **historical**: the first kebab platform changes (2026-10-30 base), superseded by `uefi-kebab`; kept only for the record |
| `unixnu-old-fw-local-tweaks.patch` | UniXNU at `old-fw` | **historical**: the uncommitted framework tweaks the retired `old-fw` branch carried; kept for the record. The old-fw branch is tag `archive/old-fw-2026-12-kebab` |
| `unixnu-adt-nodes.patch` | `scripts/unixnu/` in UniXNU | **historical**: the ADT node injection the old framework needed. Format 2 builds the ADT with the common generator from `dts/kebab.dts` and `dts/sm8250.dtsi`; no device ADT tool exists any more |
| `mu-kebab-ufs-bringup.patch` | Mu-Silicium (git patch, applies on top of the fork before the initrd switch) | **historical**: the December firmware work that is now in `uefi-kebab` (KebabUfsClockDxe, KebabFwLogDxe, KebabRpmhProbeDxe, KebabBootLog and the console fixes). The fork has moved on to the standard initrd payload path |

## XNU patch series

`patches/xnu/series` lists the active board patches, applied in order to target-local
XNU sources by the kernel step:

| Patch | What it does |
| --- | --- |
| `10063-kebab-bringup.patch` | the bring-up: pexpert GIC/timer and console for the board, 4 KiB early boot, BSD UFS driver (`bsd/dev/kebab_ufs.c`), BSD init changes, the firmware-log dump and the `kebabfwlogstop` diagnostic; it also carries the SMMU bypass mapping, the AH8 clear, the `kebabsmmu`/`kebabclkreq`/`kebabnonop` switches, the NOP-first path and the RPMh BCM vote |
| `10063-kebab-adt-ufshc.patch` | the follow-up for the format 2 ADT: `kebab_ufs.c` reads the UFS host from `/arm-io/ufshc` and translates the offset through `/arm-io` `ranges` |
| `10063-kebab-ufs-normal.patch` | default normal UTRL flow when no diagnostic boot args are given: installs both `UTRLBA` and `UTMRLBA`, keeps the task list stopped, and adds the production mode defaults and `kebabfwlogfull` to scan the full firmware log ring. The 2026-12-23 hardware runs still leave `DBR=0x1` after the first doorbell |

`docs/patches/xnu-history/` keeps the earlier iteration patches (staging markers,
timed resets, probe variants) for the record; none is in the series.

## Where the firmware actually lives

The kebab platform package is published as
[`chizuki67889/uefi-kebab`](https://github.com/chizuki67889/uefi-kebab), a
Mu-Silicium fork. The fork's recent commits are the kebab platform package, the
UFS PHY bring-up, the SEC entry-argument HOB for the initrd handoff, the
Mu_Basecore patch in `Resources/MuPatches/mu-basecore-kebab.patch`, and, before
2026-12-21, the EDK2 UFS stack. The current `uefi-kebab` fork `236f272` (Mu-Silicium
upstream `afbb34f` merged; `f3411f3` re-enabled the vendor UFSDxe) still does
not build `QcomUfsDxe` or `UfsPassThruDxe`/`ScsiBusDxe`/`ScsiDiskDxe`, and the
vendor `UFSDxe` is enabled in `DXE.inc`/`APRIORI.inc` for host/IOMMU
initialization;
`TzDxeLA`/`PILDxe` stay unbuilt after the 2026-12-23 black screen. The adapter
source remains for reference. Before removal, the stack
booted the menu and had been bound on hardware, but it did not read UFS: on
2026-12-20 it installed and reached the PreLinkStartup callback, then
`DME_LINKSTARTUP` returned `UCMDARG2[7:0] = 0x1` (FAILURE) while HCS already
reported DP. A `SkipLinkStartup=TRUE` build dropped to 900E in the UEFI stage
before the first transfer. The kernel driver now owns UFS. The `feeds.toml`
override pins the kebab `edk2` feed to `mu_basecore` `e6a6ed8` so it matches
Mu-Silicium's `Common/Mu` submodule.

The boot image's firmware FDT is the phone's own live device tree, not
`dts/kebab.dts`: the format-2 board DTS feeds only the common ADT generator. The
firmware preflight checks `.cache/firmware/live.dtb` against the SHA-256 in
`proprietary-files.txt` and copies it to `device-tree/firmware.dtb`, which
`board.toml` names in `[bootimg] dtb`. The Mu-Silicium `Resources/DTBs/kebab.dtb`
tree was tested as the boot image DTB and the image returned to fastboot, so it
is not used.

## `mu-basecore-kebab.patch`

The decisive hunk is in `MdeModulePkg/Core/Dxe/Event/Event.c`:

```c
#define SKIP_INDEX   0xFFFF
#define SKIP_ALL     1
...
if (!SKIP_ALL && (Index != SKIP_INDEX)) {
  CoreNotifyEvent (Event);
}
```

Set `SKIP_ALL` to 0 to notify normally and bisect by index with `SKIP_INDEX`.

## `unixnu-bootimg-dtb.patch`

One change in `scripts/unixnu/bootimg.py`: when `header_version` is 2 or more,
write the patched tree next to the kernel and pass `--dtb` to `mkbootimg`. The
same tree is already appended to the kernel (`Image.gz-dtb`), which is what the
loader reads; the header field is what the ABL checks.

## Skipping a kernel function at runtime

`scripts/patch-func-ret.py` rewrites one function's first instruction to `ret` in
a copy of the kernel:

```sh
python3 scripts/patch-func-ret.py <kernel.macho> _PE_create_console
```

Pass `--output` to keep the original file. This is how the bring-up separated
console problems from boot-path problems before the panel console worked.
