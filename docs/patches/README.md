# Local patches

The trees these patch are upstream repositories or their submodules, which this
device repository must not modify, so the changes are kept here as patches and
applied by the pipeline or by hand with `git apply` from the root of the target
repository.

| Patch | Applies to | Purpose |
| --- | --- | --- |
| `darwinboot-kebab.patch` | `drivers/DarwinBoot` (UniXNU component, pinned at `59fcf5d` by upstream main) | kebab load-address fix: prefer the base of DRAM, skip memory below `0x40000000` and retry `ExitBootServices` 16 times. The generic lowest fit lands at `0x7D000` and the kernel faults during relocation. Applied (idempotently) by `scripts/kebab-firmware-preflight.py` before the firmware build |
| `mu-basecore-kebab.patch` | the `{edk2}` (Mu_Basecore) feed checkout | kebab boot fixes in the DXE core: the ExitBootServices notification guard (`Event.c`), the EBS checkpoint marks (`DxeMain.c`), `LockCapsuleInterface` returning early because that handler hangs here (`CapsuleService.c`), and `RamDisk.asl` dropped from the RamDiskDxe INF because `iasl` is unavailable. Applied by `board.toml` `[firmware] patches` from `Resources/MuPatches/mu-basecore-kebab.patch` in `uefi-kebab`, and reverted after the build |
| `unixnu-bootimg-dtb.patch` | `scripts/unixnu/bootimg.py` in the UniXNU checkout | passes `--dtb` for header version 2 images: the OnePlus 8T ABL rejects an image whose dtb field is empty ("DTB image must not be empty"). Upstream main only appends the tree to the kernel, so this one is applied by hand to the build checkout |
| `unixnu-old-fw-local-tweaks.patch` | UniXNU at `old-fw` | **historical**: the uncommitted framework tweaks the retired `old-fw` branch carried; kept for the record. The old-fw branch is tag `archive/old-fw-2026-12-kebab` |
| `unixnu-adt-nodes.patch` | `scripts/unixnu/` in UniXNU | **historical**: the ADT node injection the old framework needed. On upstream main the device generates its ADT with `scripts/make-kebab-adt.py` (`[payload.adt] tool`), so this patch is no longer applied |
| `mu-silicium-kebab.patch` | Mu-Silicium | **historical**: the first kebab platform changes (2026-10-30 base), superseded by `uefi-kebab`; kept only for the record |
| `mu-kebab-ufs-bringup.patch` | Mu-Silicium (git patch, applies on top of the current fork) | the December firmware work: `KebabUfsClockDxe` (PHY bring-up, SMMU stream re-open), `KebabFwLogDxe`, `KebabRpmhProbeDxe`, `KebabBootLog`, `KebabRamDisk`, the DSC/FDF wiring and the frame-buffer console fixes. Identical to `chizuki67889/uefi-kebab@3b39662` |

## Where the firmware actually lives

The kebab platform package is published as
[`chizuki67889/uefi-kebab`](https://github.com/chizuki67889/uefi-kebab), a
Mu-Silicium fork. `mu-kebab-ufs-bringup.patch` is the same delta as a patch, so
the firmware can also be rebuilt from this repository alone by applying it to a
clean Mu-Silicium checkout.

`Platforms/OnePlus/kebabPkg/Driver/KebabRamDisk/` is tracked in `uefi-kebab`; the
separate `KebabRamDisk` repository that used to carry it is retired.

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
