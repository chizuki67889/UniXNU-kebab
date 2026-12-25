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

The checkout is upstream UniXNU `main` (`ccd2dc1`, synced 2026-12-25); `uefi-kebab` is `236f272` (Mu-Silicium upstream `afbb34f` merged, kernel-UFS path, SMMU bypass banks, UEFI UFS stack removed, vendor UFSDxe re-enabled, and the KEBAB_UFS_DUMP_ONLY dump-only mode). The local framework fork `chizuki67889/UniXNU` is `df9d72e` and also carries the Linux host build fixes (`UNIXNU_XCRUN`, `UNIXNU_TCSH`, and the v2 `--dtb` argument). `docs/patches/unixnu-bootimg-dtb.patch` is a framework patch that has to be applied by hand to the upstream checkout (`git -C ../UniXNU apply ../UniXNU-kebab/docs/patches/unixnu-bootimg-dtb.patch`); it is rebased to upstream main `6a8a363` (still applies unchanged to the current `ccd2dc1`; the local Linux fork already carries it) and scoped to header version 2 with `append_dtb`, because upstream main appends the device tree to the kernel but leaves the header dtb field empty, and the 8T ABL rejects that. `docs/patches/darwinboot-kebab.patch` is rebased to DarwinBoot `28bf7ae`; upstream retries `GetMap` 16 times but has no excluded-range window for the iPadOS 17 profile, so the patch stays. `feeds.toml` overrides the framework `edk2` feed to `mu_basecore` `e6a6ed8`, matching Mu-Silicium's `Common/Mu`; the `Resources/MuPatches/mu-basecore-kebab.patch` in `uefi-kebab` is rebased to that commit.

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

## Current stage (2026-12-25)

* Firmware, boot menu, payload volume and DarwinBoot are verified on hardware.
* The firmware fork `236f272` (Mu-Silicium `afbb34f` merged) still excludes the EDK2 `UfsPassThruDxe`/`ScsiBusDxe`/`ScsiDiskDxe` stack and keeps `QcomUfsDxe` source-only, but re-enables the vendor `UFSDxe` in `DXE.inc`/`APRIORI.inc`; it reaches the kernel. The normal FD from `f3411f3` is `9cee0e4d...`; the `KEBAB_UFS_DUMP_ONLY=1` build is FD `15409997...`. `TzDxeLA`/`PILDxe` stay unbuilt: adding them with UFSDxe (`kerneltest12`, FD `ab773f91...`) black-screened before the menu. `KebabUfsClockDxe` normally maps the UFS streams through bypass context banks and has a read-only dump-only mode.
* 2026-12-20: the open-source stack installed (`QcomUfsDxe` steps 1-7) and bound through platform callback phase 2 (PreLinkStartup). `DME_LINKSTARTUP` returned `UCMDARG2[7:0] = 0x1` (FAILURE) while HCS already reported DP, so `UfsDeviceDetection` failed. Setting `SkipLinkStartup=TRUE` adopted the existing link and dropped to 900E in the UEFI stage before reading any UFS descriptor (likely the first UTRL doorbell). The stack was then removed from the build.
* The format-2 boot image with the handset's live device tree as the boot image firmware FDT (`.cache/firmware/live.dtb` -> `device-tree/firmware.dtb`) reaches the UniXNU menu with the xnu entry. The same image with the minimal format-2 `hardware.dtb`, and a build with the Mu-Silicium kebab tree, return to fastboot.
* The old-fw images `noBootLog247-S-boot.img` / `noBootLog251-A-boot.img` boot when flashed directly (FD-embedded payload, no ramdisk).
* The 2026-12-19 upstream-sync kernel (`2d093b3c`) reached `bsd_init` and `vfs_mountroot` when no UTRL doorbell was attempted; it loops on the UFS root (`root unavailable: 22`, `bdswp: open failed 19`, `cannot mount root, error = 19`). The old-fw kernel also builds and boots to `bsd_init` and `mountroot`.
* UFS: the PHY locks and the link is up from firmware (`pcs raw 1 ready 1 at 0 ms`), the host reports DP and the ready bits. UIC `DME_LINKSTARTUP` completes `UCCS` but returns `UCMDARG2[7:0] = 0x1` (FAILURE); the earlier "link startup is clean" note checked `IS` only. Both UTRLBA and UTMRLBA are installed; the task list stays stopped.
* 2026-12-21 kernel measurements: SMMU bypass mapping is real (`0x0e0`->bank 73, `0x4e0`->bank 72; `CBAR=0x10000`, `CBA2R=1`, `SCTLR=0`), `IDR2=0x5111` (36-bit), and `gfsr=0`. CFG2/AH8 clk_req and GCC branches read ready; ICE is already bypassed (`0x80000000`). The first doorbell store retires (`MARK_WR`), but the controller never clears `UTRLDBR` (`DBR=0x1`). NOP OUT as the first command fails the same way.
* 2026-12-23 kernel measurements with the vendor-UFSDxe firmware (KebabUfsClockDxe also runs): UFSDxe leaves its own task-management base (`UTMRBA=0x9a126000`), and KebabUfsClockDxe has already installed the bypass stream mapping. The kernel now always installs `UTRLBA` and `UTMRLBA` while keeping the task list stopped, clears the AH8 idle timer (`0x18=0`), and has boot-arg switches `kebabsmmu`, `kebabclkreq` and `kebabnonop`. `kerneltest14` (`45ada596` kernel, boot `51c9a076`, FD `9cee0e4d`) read back both bases as `0x206f30000`/`0x206f33000`, showed `ah8timer 0`, kept the SMMU bypass mapping on with CFG2/BCM off, and still ended at `NOP_WR ... DBR 0x1`; the photo still shows the AMFI `allow3rdParty = false` line below it, so other CPUs/framebuffer console are alive. `kerneltest15` is skipped because `KebabUfsClockDxe` already overwrote UFSDxe's SMMU mapping; `kerneltest16` (SMMU mapping off, TUR-first) is built but unflashed.
* 2026-12-25 framework sync: the fork merged upstream UniXNU `ccd2dc1` (GopFramebuffer `c24022f` for macOS CursorPlane, swap-queue slots and mode blocks; macOS CI/security changes and arm64e patch promotions) and is at `df9d72e`. Firmware merged upstream `afbb34f` and is at `236f272`. The iPadOS 17 device configuration is unchanged; `docs/patches/unixnu-bootimg-dtb.patch` still applies to the current upstream `ccd2dc1`. The saved Experiment C images were built before this sync (local framework `46537e3`, kernel `57833ba0`).
* The RPMh TCS1 sequence is proven on hardware: TCS0 is the firmware's busy path (`ctrl 0x1010000`, `cmden 0x3`); TCS1 (`ctrl 0x10000`, `status 0x1`, `cmden 0x0`) was selected. With `IRQ_ENABLE` left at `0x1` and completion polled from `CMD_STATUS`/idle, `SN7`/`SN0`/`SH0`/`MC0`/`ACV`/`SN11` and the added `cpu-ufs` BCMs `SH4`/`CN0` all completed (`done 1 cmdst 0x10101 status 0x1`); ACV used `vote_x=0`, `vote_y=0x8`. The first NOP still ends at `NOP_WR ... DBR 0x1` with no `NOP_DONE` or timeout.
* 2026-12-24 experiments: Experiment A (TUR-first + I bit, image `84e62e74...`, old kernel `45ada596` / FD `9cee0e4d`) still ends at `DBR 0x1`; `MARK_WR`, `MARK_DBR`, `MARK_B`, `MARK_C` and `smmu fault` all returned, and the wedge is in the `while (ufs_rd(REG_UTRLDBR) & 1)` loop. Experiment B high (dump-only FD `15409997...`, kernel `5ecf4bac`, `kebabsmmu=0`) read native `UTRLBA 0x9a12f000` / `UTMRLBA 0x9a130000` and `scr0 0x2d0406` (`USFCFG=1`), found no valid SMR for `0x0e0`/`0x4e0` (streams detached), then our diagnostic kernel panicked in a 16 MiB frame-buffer `ml_io_map` before the observer threads; no bar/DBR data. Experiment C images (dump-only FD + kernel `57833ba0`, `kebabsmmu=1`) are prepared, unflashed.
* Last flashed image: `analysis/expB-fwdump-high-b5cd8ebc-boot.img` (Experiment B high, now at its diagnostic panic); Experiment A was flashed immediately before it. Experiment B low (`analysis/expB-fwdump-low-256dba11-boot.img`) is **DO NOT FLASH**. Prepared, unflashed: `analysis/expC-dumpfw-smmu1-high-9c94b4e6-boot.img` and `analysis/expC-dumpfw-smmu1-low-2d420371-boot.img`; fallback: `analysis/fallback-new-upstream-f42cf528-boot.img`.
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
| Relying on the SMMU detach | the UFS stream ids are detached by the firmware and were re-opened as bypass; the doorbell still wedged (251-A). The current firmware and kernel instead use bypass context banks |
| Moving the DMA window | the low window now activates after the `kebab233a` parse fix, but the device-mapped window hits the known `bzero`/`dc zva` fault; `IDR2=0x5111` shows 36-bit SMMU width, so the ordinary kernel DMA address is valid |
| NOP OUT as the first command | the NOP-only image (`kerneltest7b-val-ab3c4e07-boot.img`) still read `DBR=0x1` after `NOP_WR` |
| Enabling `TzDxeLA`+`PILDxe` with the vendor UFSDxe | `kerneltest12` (FD `ab773f91...`) black-screened before the menu; the UFSDxe-only image (FD `9cee0e4d...`) reaches the kernel |
| Enabling the RPMh TCS1 interrupt with no XNU handler | `kerneltest9` set `IRQ_ENABLE` to `0x7` and stalled after the BCM prectrl; leaving it at `0x1` (`kerneltest10`) let all six votes complete |
| Asserting the PHY soft reset | it is already released at boot, and asserting it is what kills the controller (242-A) |

## Firmware facts that are expensive to rediscover

* `ExitBootServices` never returns unless its notifications are skipped; see
  `Resources/MuPatches/mu-basecore-kebab.patch` in `uefi-kebab`.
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
