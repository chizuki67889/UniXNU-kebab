# Local patches

The trees these patch are upstream repositories or their submodules, which this
device repository must not modify, so the changes are kept here as patches. They
are applied by the packaging steps or by hand with `git apply` from the root of
the target repository.

| Patch | Applies to | Purpose |
| --- | --- | --- |
| `darwinboot-kebab.patch` | `drivers/DarwinBoot` (`UniXNU/DarwinBoot`) | loads the kernel above `0x40000000` instead of the lowest fitting run, and logs each `ExitBootServices` attempt with its status, retrying 16 times |
| `unixnu-adt-nodes.patch` | `scripts/unixnu/` in `UniXNU` | ADT nodes XNU looks up by property, and the bootimg DTB pass-through |
| `unixnu-bootimg-dtb.patch` | `scripts/unixnu/bootimg.py` in `UniXNU` | passes `--dtb` for header version 2 images; without it `mkbootimg` writes an image ABL rejects with `DTB image must not be empty` |
| `unixnu-old-fw-local-tweaks.patch` | `UniXNU` at `old-fw` | the uncommitted framework tweaks the retired `old-fw` branch carried (ADT node injection, bootimg v2 DTB, panic-screen scale, LLVM tarball); kept for the record |
| `mu-silicium-kebab.patch` | Mu-Silicium | **historical**: the first kebab platform changes (2026-10-30 base), superseded by `uefi-kebab`; kept only for the record |
| `mu-basecore-kebab.patch` | the `{edk2}` (Mu_Basecore) feed checkout | the four kebab boot fixes in the DXE core: the ExitBootServices notification guard (`Event.c`), the EBS checkpoint marks (`DxeMain.c`), `LockCapsuleInterface` returning early because that handler hangs here (`CapsuleService.c`), and `RamDisk.asl` dropped from the RamDiskDxe INF because `iasl` is unavailable. Applied by `board.toml` `[firmware] patches` from `Resources/MuPatches/mu-basecore-kebab.patch` in `uefi-kebab`, and reverted after the build |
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

## `unixnu-adt-nodes.patch`

Two changes in `scripts/unixnu/`:

1. `bootimg.py` passes `--dtb` for header version 2 images.
2. `devicetree.py` gains `_inject_xnu_nodes`, which appends the nodes XNU looks
   up but the tagged-node path does not produce:

   | Node or property | Why XNU wants it |
   | --- | --- |
   | `arm-io/gic` `interrupt-controller = "master"` | `SecureDTFindEntry("interrupt-controller", "master")` finds the PIC by this string |
   | `arm-io/timer` | `pe_arm_map_interrupt_controller()` needs a timer node, otherwise `ml_init_timebase` never runs |
   | `gic` `virtual-timer-intid = 27` | the virtual timer INTID the GIC driver arms |
   | `/pram` + `/chosen/embedded-panic-log-size` | the panic log region the kernel writes and the loader reads back |

   The region defaults to `0x17F00000`/1 MiB inside the 3 GiB window at
   `0xC0000000` and can be moved with a `[pram]` table in `board.toml`.

## Skipping a kernel function at runtime

`scripts/patch-func-ret.py` rewrites one function's first instruction to `ret` in
a copy of the kernel:

```sh
python3 scripts/patch-func-ret.py <kernel.macho> _PE_create_console
```

Pass `--output` to keep the original file. This is how the bring-up separated
console problems from boot-path problems before the panel console worked.
