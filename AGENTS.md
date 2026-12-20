# Device agent guide - OnePlus 8T (kebab)

This repository owns the board tree, peripheral wiring, component selection,
firmware selection, partition layout and packaging for the OnePlus 8T (KB2000,
SM8250). The authoritative state is [`porting.toml`](porting.toml); the
measurements behind it are in [`docs/bring-up.md`](docs/bring-up.md), and what is
deliberately absent is in [`docs/provenance.md`](docs/provenance.md).

## Read first

| Task | Required reading |
| --- | --- |
| Every change | [Porting](https://unixnu.com/porting/), [device repository](https://unixnu.com/porting/device-repository), [record guide](https://unixnu.com/porting/records) |
| Hardware | [Device tree](https://unixnu.com/porting/device-tree), [matching](https://unixnu.com/drivers/device-tree-matching), `dts/kebab.dts`, `UniXNU-sm8250-common` (`dts/sm8250.dtsi`, `kits/Sm8250Platform`) |
| Firmware | [UEFI firmware](https://unixnu.com/porting/uefi-firmware), `docs/patches/`, `chizuki67889/uefi-kebab` |
| Kernel | [Source and patches](https://unixnu.com/xnu/source-and-patches), [boot arguments](https://unixnu.com/xnu/boot-arguments), `patches/xnu/series` |
| Images | [Prelink](https://unixnu.com/concepts/prelink), [payload](https://unixnu.com/concepts/payload), [packaging](https://unixnu.com/porting/packaging) |
| Storage | [UFS](https://unixnu.com/porting/ufs), `docs/bring-up.md` (December sections) |
| Debugging | [Log capture](https://unixnu.com/porting/log-capture), `docs/log-capture.md` |

## Build

One command builds dependencies, preflight, patches, kernel, package, firmware,
payload, boot image and the manifest, with this repository, `UniXNU` and
`uefi-kebab` checked out as siblings:

```sh
UNIXNU_UNIQUE_CHIP_ID=<8 hex digits> scripts/package.sh --os 17 --uefi ../uefi-kebab
```

The firmware step applies `board.toml` `[firmware] patches` — `Resources/MuPatches/mu-basecore-kebab.patch` in `uefi-kebab` — to the edk2 (Mu_Basecore) checkout and runs the preflight (`scripts/kebab-firmware-preflight.py`). The preflight checks the handset's live device tree at `.cache/firmware/live.dtb` against the SHA-256 in `proprietary-files.txt`, copies it to `../device-tree/firmware.dtb` for `[bootimg] dtb`, and applies `docs/patches/darwinboot-kebab.patch` to the DarwinBoot component.

The checkout is upstream UniXNU `main` (`f10b5e9`, synced 2026-12-20); `uefi-kebab` is `b271003` (Mu-Silicium upstream `08e225d` merged, plus `QcomUfsDxe` and the EDK2 UFS stack). The local framework fork `chizuki67889/UniXNU` is `389c87d` and also carries the Linux host build fixes (`UNIXNU_XCRUN`, `UNIXNU_TCSH`, and the v2 `--dtb` argument). `docs/patches/unixnu-bootimg-dtb.patch` is a framework patch that has to be applied by hand to the upstream checkout (`git -C ../UniXNU apply ../UniXNU-kebab/docs/patches/unixnu-bootimg-dtb.patch`); it is rebased to upstream main `f10b5e9`, which appends the device tree to the kernel but leaves the header dtb field empty, and the 8T ABL rejects that. `docs/patches/darwinboot-kebab.patch` is rebased to DarwinBoot `28bf7ae`; upstream retries `GetMap` 16 times but has no excluded-range window for the iPadOS 17 profile, so the patch stays.

The hardware tree is format 2: `dts/kebab.dts` includes the SoC `sm8250.dtsi`, and the common ADT generator builds the ADT from the compiled tree, the OS profile identity and the board `[adt]` tables. `[payload.adt]` holds only the platform seed inputs and the DarwinBoot window; do not add a device ADT tool. The payload is the boot image Android ramdisk, published by `UniXNURamDiskDxe`; the firmware FD is the 3 MiB FVMAIN only. `scripts/package.sh --check` stops after deps, preflight and patches: it takes a
minute and is the fastest way to tell whether pins, patches and configuration
still resolve. Builds run on the machine that owns the phone; the repository carries the
official `package` workflow (manual dispatch, `UNIXNU_UNIQUE_CHIP_ID` secret; it
needs the proprietary inputs under `.cache/firmware`, including `live.dtb`) and
the Device documentation / `Porting record` check that runs on push and pull request.

For a single stage on a prepared tree:

```sh
./unixnu defconfig kebab_defconfig -D ../UniXNU-kebab
./unixnu status --json -D ../UniXNU-kebab
./unixnu build kernel -D ../UniXNU-kebab
./unixnu build payload -D ../UniXNU-kebab --kernel <kernel.macho> --uefi ../uefi-kebab --unique-chip-id <hex>
./unixnu build firmware -D ../UniXNU-kebab --uefi ../uefi-kebab
./unixnu bootimg -D ../UniXNU-kebab --uefi ../uefi-kebab   # dtb from [bootimg] dtb, ramdisk = payload
```

Outputs land under `out/kebab/ipados-17.7.11-21H461/kebab/`: `kernel/kernel.macho`,
`payload/payload.img`, `boot/boot.img`, `package.manifest.json`.

## Current stage (2026-12-20)

* Firmware, boot menu, payload volume and DarwinBoot are verified on hardware.
* The firmware fork `b271003` builds `QcomUfsDxe` with EDK2 `UfsPassThruDxe`/`ScsiBusDxe`/`ScsiDiskDxe` and removes the vendor `UFSDxe`; the menu still boots.
* 2026-12-20: the stack installs (`QcomUfsDxe` steps 1-7) and binds through platform callback phase 2 (PreLinkStartup). `DME_LINKSTARTUP` returns `UCMDARG2[7:0] = 0x1` (FAILURE) while HCS already reports DP, so `UfsDeviceDetection` fails. Setting `SkipLinkStartup=TRUE` adopts the existing link and drops to 900E in the UEFI stage before reading any UFS descriptor (likely the first UTRL doorbell). The stack has not read UFS.
* The format-2 boot image with the handset's live device tree as the boot image firmware FDT (`.cache/firmware/live.dtb` -> `device-tree/firmware.dtb`) reaches the UniXNU menu with the xnu entry. The same image with the minimal format-2 `hardware.dtb`, and a build with the Mu-Silicium kebab tree, return to fastboot.
* The old-fw images `noBootLog247-S-boot.img` / `noBootLog251-A-boot.img` boot when flashed directly (FD-embedded payload, no ramdisk).
* The 2026-12-19 upstream-sync kernel (`2d093b3c`) reached `bsd_init` and `vfs_mountroot` when no UTRL doorbell was attempted; it loops on the UFS root (`root unavailable: 22`, `bdswp: open failed 19`, `cannot mount root, error = 19`). The current normal UFS path (`251b7a17`, no diagnostic flags, task-management base skipped, no `kebabgcc`) still stops at `KEBAB UFS: MARK_PRE ringing slot 0` and drops to 900E. The old-fw kernel also builds and boots to `bsd_init` and `mountroot`.
* UFS: the PHY locks and the link is up from firmware (`pcs raw 1 ready 1 at 0 ms`), the host reports DP and the ready bits. UIC `DME_LINKSTARTUP` completes `UCCS` but returns `UCMDARG2[7:0] = 0x1` (FAILURE); the earlier "link startup is clean" note checked `IS` only. The current normal path installs the UTRL list and leaves the task-management base alone. The first doorbell's descriptor fetch wedges the interconnect (`0x05C6/0x900E`); the UEFI stack hits the same wall after adopting the link (2026-12-20).
* The layer upstream has and this port does not is the `ufs-ddr` interconnect vote (`icc_set_bw`) in `ufs_qcom_icc_init()`, cast through RPMh. The UEFI stack's next failure is the first UTRL command after adopting the link, so isolate that (safe halt before `UfsExecNopCmds`) or implement the vote.
* `boot_a` is on the safe fallback `analysis/fallback-new-upstream-f42cf528-boot.img`.
* Display, touch, GPU and Wi-Fi are not started; the defconfig keeps them off.

## Do not retry without new information

Each of these cost a flash cycle and is documented with its image in
`docs/bring-up.md`:

| Direction | Why it is closed |
| --- | --- |
| Writing `REG_UFS_CFG1` from XNU | the store never retires once the QSERDES PLL is reset (241-A), and after the SerDes start even a load stalls (244-A) |
| Reading `phy+0x0d80` to see the lock | the read stalls the bus; the firmware reports readiness instead (242-A/243-A) |
| UIC `DME_GET` / `DME_SET` | from the DXE they leave the engine unusable (248-A/249-A), from the kernel they panic (250-A) |
| Re-issuing `DME_LINKSTARTUP` after HCS already reports DP | `UCCS` completes but `UCMDARG2[7:0]` is `0x1` (FAILURE); the firmware now sets `SkipLinkStartup=TRUE` to adopt the existing link (2026-12-20). The earlier `IS 0x0` reading did not check `UCMDARG2` |
| Moving the DMA window | 0x94000000 below 4 GiB behaves exactly like high memory (246-A) |
| Relying on the SMMU detach | the UFS stream ids are detached by the firmware and are re-opened as bypass; the doorbell still wedges (251-A) |
| Asserting the PHY soft reset | it is already released at boot, and asserting it is what kills the controller (242-A) |

## Firmware facts that are expensive to rediscover

* `ExitBootServices` never returns unless its notifications are skipped; see
  `docs/patches/mu-basecore-kebab.patch`.
* The kernel must be loaded above `0x40000000` with a 3 GiB window, otherwise
  `arm_vm_init`'s early I/O page tables do not fit.
* The boot image's firmware FDT **must** be the handset's live device tree; it
  keeps `cont_splash_region@9c000000` and its alias, which ABL needs to hand over
  the framebuffer. The format-2 board DTS feeds the ADT only; the Mu-Silicium
  kebab tree is not accepted as the boot image FDT.
* The SEC must publish the entry-argument HOB (`DAEE82E6-...`) with the firmware
  FDT address, or `UniXNURamDiskDxe` reports `no entry argument HOB` and the menu
  has no entries. `uefi-kebab` SEC does; the FD/stack cache maintenance has to be
  write-back-invalidate so the store survives.

## Probes (debugging technique)

`board.toml` currently has no entry probe. For a bisect, add
`entry_probe_reset_delay`, `entry_probe_reset_after` and
`entry_probe_reset_in`, then remove them:

```toml
entry_probe_reset_delay = 6
entry_probe_reset_after = "_machine_conf"
entry_probe_reset_in = "_machine_startup"
```

A reboot six seconds after the stage bars means the probe point was reached; a
still screen means the hang is at or before it. An inline-assembly probe
hardcoded to an identity map crashes once `arm_vm_init` closes that mapping and
looks exactly like a kernel hang.

## Record

Update the affected [`porting.toml`](porting.toml) area with every change, then
run the checker from a UniXNU checkout:

```sh
python3 scripts/porting-record.py check --device ../UniXNU-kebab
```

Keep the README concise; the record carries the evidence, and
`docs/bring-up.md` carries the chronology.
