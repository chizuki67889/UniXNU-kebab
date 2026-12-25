# UniXNU kebab

Device support for the OnePlus 8T (KB2000), codename `kebab`, with Qualcomm
SM8250. The device profile selects
[UniXNU-sm8250-common](https://github.com/chizuki67889/UniXNU-sm8250-common).
One branch builds the iPadOS 17 profile; `--os 17` picks it.

## Structure

| Path | Contents |
| --- | --- |
| `porting.toml` | Subsystem inputs, findings, evidence and completion criteria (fourteen areas) |
| `board.toml` | Device configuration, component selection, donor IPSW, firmware, ADT, payload and boot-image parameters |
| `feeds.toml` | Pinned SM8250 source |
| `configs/kebab_defconfig` | Device kernel settings: device-tree platform, `ArmCpu`, native timer and PAN, source corecrypto and pthread. Device drivers the patches reference resolve to the weak definitions in `scripts/kebab_stubs.c`; `CONFIG_XNU_NATIVE_UFS` is off because storage is the BSD driver |
| `dts/kebab.dts` | Board tree: includes the shared `sm8250.dtsi` (CPUs, PSCI, GICv3, UFS host) and adds the memory window and the splash reservation |
| `patches/xnu/series` | Board patch series: the bring-up patch, the `/arm-io/ufshc` ADT patch and the normal UTRL path patch |
| `proprietary-files.txt` | Firmware input paths, sources and hashes; nothing there is committed |
| `package/` | Device kit (`package/unixnu.toml`): boot menu configuration |
| `scripts/` | Archive builders, patchers and `package.sh` |
| `docs/bring-up.md` | Chronological hardware measurements and the images they produced |
| `docs/provenance.md` | What is deliberately absent from this repository and how derived data is licensed |
| `docs/patches/` | Firmware and framework patches; `xnu-history/` keeps the earlier bring-up patch series |
| `unixnu.lock` | Source pins written by `unixnu fetch` |

## Status (2026-12-25)

Tested on a KB2000 (12+256, unlocked). Hardware observations are in
`porting.toml`, the device record page and `docs/bring-up.md`.

| Area | State |
| --- | --- |
| Firmware, boot menu, payload volume, DarwinBoot | verified on hardware; the boot image carries the handset live device tree as its firmware FDT (staged by the firmware preflight from `.cache/firmware/live.dtb`), while the format-2 board DTS feeds the ADT only. The 2026-12-25 `uefi-kebab` fork `236f272` (Mu-Silicium `afbb34f` merged) carries the vendor UFSDxe path and adds the `KEBAB_UFS_DUMP_ONLY` diagnostic mode, built as dump-only FD `15409997...` for Experiment B/C. The earlier 2026-12-23 firmware `f3411f3` builds the normal FD `9cee0e4d...`; the UFSDxe+`TzDxeLA`+`PILDxe` build (FD `ab773f91...`, `kerneltest12`) black-screened before the menu, so those two modules are not built. The UFSDxe-enabled FDs reach the kernel |
| UEFI UFS stack | the EDK2 `UfsPassThruDxe`/`ScsiBusDxe`/`ScsiDiskDxe` stack and its `QcomUfsDxe` adapter are out of the build; `QcomUfsDxe` remains source-only. The vendor `UFSDxe` is re-enabled in `uefi-kebab` `236f272` for host and IOMMU initialization. It reaches the kernel; the dump-only mode leaves the native UFS streams detached (no valid SMR for `0x0e0`/`0x4e0`), and the kernel's first descriptor fetch still stalls. `KebabUfsClockDxe` also has the `KEBAB_UFS_DUMP_ONLY` read-only diagnostic mode. `TzDxeLA`/`PILDxe` stay unbuilt after the `kerneltest12` black screen |
| Kernel build | `scripts/package.sh` builds it with upstream UniXNU `ccd2dc1`; the `package` workflow runs the same command on a macOS runner and needs the proprietary inputs under `.cache/firmware`. The firmware edk2 feed is pinned by `feeds.toml` to `mu_basecore` `e6a6ed8`, matching Mu-Silicium `afbb34f` |
| UFS PHY, link and host | up: `KebabUfsClockDxe` runs the vendor QMP v4 sequence in firmware and reports `pcs raw 1 ready 1 at 0 ms`; the host reads `HCS` with `utrlrdy`, `utmrrdy`, `uicrdy` and DP set. UIC `DME_LINKSTARTUP` completes `UCCS` but returns `UCMDARG2[7:0] = 0x1` (control-command FAILURE), which the earlier `IS 0x0` note missed; the current normal path installs both `UTRLBA` and `UTMRLBA` while keeping the task list stopped |
| First UFS command | Experiment A (TUR-first + I bit, image `84e62e74...`, old kernel `45ada596` / FD `9cee0e4d`) still wedges at `DBR 0x1` after `MARK_C`; both `MARK_WR` and the following register reads returned and there is no `MARK_224_TUR_RETURN`. Experiment B high (dump-only FD `15409997...`, kernel `5ecf4bac`, `kebabsmmu=0`) read native `UTRLBA 0x9a12f000` / `UTMRLBA 0x9a130000`, `HCE 0x1`, `HCS 0x10f`, SMMU `scr0 0x2d0406` (`USFCFG=1`), and **no valid SMR for `0x0e0`/`0x4e0`** (native streams detached); the diagnostic kernel then panicked in a 16 MiB frame-buffer map before the watcher threads, so no bars/DBR data were collected. Experiment C images (same dump-only FD + kernel `57833ba0`, `kebabsmmu=1`) are prepared but unflashed; the old B low image is DO NOT FLASH. Details and hashes are in `docs/bring-up.md` |
| Interconnect vote | TCS1 works. TCS0 is the firmware's busy path (`ctrl 0x1010000`, `cmden 0x3`); TCS1 (`ctrl 0x10000`, `status 0x1`, `cmden 0x0`) was selected. With `IRQ_ENABLE` left untouched, `SN7`/`SN0`/`SH0`/`MC0`/`ACV`/`SN11` and the added `SH4`/`CN0` all completed (`done 1 cmdst 0x10101 status 0x1`); ACV used `vote_x=0`, `vote_y=0x8`. The votes remain off in the Experiment C arguments (they can be re-enabled with `kebabbcm=1`); Experiment A excluded NOP-first/TUR-first, and the open issue is the detached native UFS SMMU mapping |
| BSD init and root | the old-fw kernel reaches `bsd_init` and `mountroot`; `IOFindBSDRoot` waits for the root device, which is the blocked UFS command above. The 2026-12-19 upstream-sync kernel (`2d093b3c`) reached `bsd_init` and `vfs_mountroot` when no doorbell was attempted; the mountroot loop reports `root unavailable: 22` and `cannot mount root, error = 19`, with no panic visible. The current UFS path is blocked at the first descriptor fetch |
| Display, touch, GPU, Wi-Fi | not started; the defconfig keeps those drivers off |

Directions already ruled out on hardware, with the images that show it, are
listed in `docs/bring-up.md`: kernel-side `REG_UFS_CFG1` writes, `phy+0x0d80`
reads, UIC DME commands, the SMMU stream detach, high/low DMA placement as the
primary cause, and the vendor UFSDxe + `TzDxeLA`/`PILDxe` firmware. Experiment
A excluded NOP-first/TUR-first; Experiment B high showed the native UFS SMMU
streams are detached; Experiment C tests the untouched UFSDxe PHY with the
kernel's SMMU bypass mapping.

## Device tree and ADT

The hardware tree follows the format 2 model: `dts/kebab.dts` includes the
shared `dts/sm8250.dtsi` from the SoC repository and adds the board's memory
window and reservations. The common ADT generator builds the ADT from that
compiled tree, the OS profile's Apple identity tables and the board's `[adt]`
tables; the board's `[payload.adt]` supplies the platform seed inputs and the
DarwinBoot window. The kernel reads the UFS host from `/arm-io/ufshc` (the
`10063-kebab-adt-ufshc.patch` follow-up patch) and the GIC from `/arm-io/gic`.

The boot image's firmware FDT is a separate input: the handset's live device
tree (787,882 bytes, sha256 `8ba6ed34...`). `scripts/kebab-firmware-preflight.py`
checks `.cache/firmware/live.dtb` and copies it to `device-tree/firmware.dtb`,
which `[bootimg] dtb` names. The minimal format-2 tree and the Mu-Silicium kebab
tree both return to fastboot as the boot image FDT; neither is used there.

## Development record

Maintain [`porting.toml`](porting.toml) with every subsystem change. It records
hardware, configuration, procedures, findings, evidence and completion criteria
for fourteen areas. The documentation site renders this record; maintainers and
agents follow the [same guide](https://unixnu.com/porting/records). The
`Porting record` check validates structure, component coverage and updates to
findings or evidence for changed code:

```sh
# from a UniXNU checkout
python3 scripts/porting-record.py check --device ../UniXNU-kebab
```

Owner split: this repository owns board wiring, the device tree, firmware
selection, partition layout and packaging. Shared SM8250 resources (the DTSI,
config fragment and platform constants) belong to
[UniXNU-sm8250-common](https://github.com/chizuki67889/UniXNU-sm8250-common);
the UEFI firmware tree is
[uefi-kebab](https://github.com/chizuki67889/uefi-kebab), a Mu-Silicium fork
that carries the kebab platform package.

## Build

One command builds everything: dependencies, preflight, patches, kernel,
package, payload, firmware, boot image and the manifest.

```sh
UNIXNU_UNIQUE_CHIP_ID=<8 hex digits> scripts/package.sh --os 17 --uefi ../uefi-kebab
```

- The firmware preflight needs the handset's live device tree in the ignored
  proprietary cache: `adb pull /sys/firmware/fdt .cache/firmware/live.dtb`.
  The build tree links `.cache/firmware` to the device repository's cache, and
  the preflight checks the SHA-256 listed in `proprietary-files.txt`. Without
  it the build stops before the boot image is packed.
- The seed is the platform seed of the device, eight hex digits. It is baked
  into the images and stored in no repository; CI reads it from the
  `UNIXNU_UNIQUE_CHIP_ID` secret.
- Firmware inputs that are not in any repository are listed in
  [`proprietary-files.txt`](proprietary-files.txt): the handset's live device
  tree (the boot image firmware FDT and source of the DTS values, kept at
  `.cache/firmware/live.dtb`), the IPSW members the OS profile pins, and the
  `xbl`-extracted UEFI drivers the platform package references.
- The firmware volume is the 3 MiB FVMAIN only. The payload FAT image travels in
  the boot image as its Android ramdisk (`ramdisk_compression = "uefi-chunks"`,
  7.3 MiB packed); `UniXNURamDiskDxe` publishes it from
  `/chosen/linux,initrd-start`, whose FDT address the firmware SEC passes on in
  an entry-argument HOB. The payload is no longer embedded in the FD.
- **Boot image:** the 2026-12-19 upstream-sync build (`boot.img` sha256
  `f42cf528...`, kernel `2d093b3c...`) with the live DTB reaches the UniXNU menu
  and its xnu entry reaches `bsd_init`/`vfs_mountroot` when no UTRL doorbell is
  attempted; it is the safe fallback. The latest flashed image is
  `analysis/kerneltest14-hostpath-51c9a076-boot.img` (kernel `45ada596...`,
  firmware FD `9cee0e4d...`). It installs both list bases and clears AH8, with
  the SMMU bypass mapping on and CFG2/BCM off, and still ends at
  `NOP_WR ... DBR 0x1`. `analysis/kerneltest15-smmuoff-f468cffd-boot.img`
  (SMMU mapping off, NOP-first) and
  `analysis/kerneltest16-smmuoff-tur-da17b5f7-boot.img` (SMMU mapping off,
  TUR-first) are built and unflashed; the details are in `docs/bring-up.md`.
  `fastboot boot` is rejected by ABL, so images are flashed to `boot_a`.
- Outputs land under `out/kebab/<profile>/<config>/` of the UniXNU checkout:
  `boot/boot.img`, `payload/payload.img`, `kernel/kernel.macho` and
  `package.manifest.json`.
- `--check` stops after deps, preflight and patches; it is the quickest way to
  confirm the configuration still resolves.

Images are built on the machine that owns the phone: a clean rebuild takes about
40 minutes (the kernel step dominates) and changing only boot arguments reuses
everything and finishes in a few minutes. The repository carries the official
`package` workflow (manual dispatch on a macOS runner, with the seed in the
`UNIXNU_UNIQUE_CHIP_ID` secret) and the official `Porting record` check, which
runs on push and pull request.

The build checkout is upstream UniXNU `main` (`ccd2dc1`, synced 2026-12-25) with
the components it pins (ArmCpu `13a27d44`, ArmDTPlatform `8491e98`, DarwinBoot
`28bf7ae`, GopFramebuffer `c24022f`, XnuPrelink `0ac4483`, AppleKeyStoreState `f08daac`); `uefi-kebab` is
`236f272` (Mu-Silicium upstream `afbb34f` merged, plus the kernel-UFS path,
SMMU bypass banks, the UEFI UFS stack removed, the vendor UFSDxe re-enabled and
the `KEBAB_UFS_DUMP_ONLY` mode). The local framework fork
`chizuki67889/UniXNU` is at `df9d72e` and also carries the Linux host build fixes
(`UNIXNU_XCRUN`, `UNIXNU_TCSH` and the v2 `--dtb` argument).
The 2026-12-25 sync brings upstream's GopFramebuffer `c24022f` update (macOS
CursorPlane, swap-queue slots and mode blocks), the macOS CI/security changes
and the arm64e patch promotions; the iPadOS 17 device configuration is
unchanged. The Experiment C images already saved were built before this sync
(local framework `46537e3`, kernel `57833ba0`); the sync does not rebuild
them.
`scripts/package.sh` is the upstream `templates/package.sh` unchanged. Two
patches in [`docs/patches/`](docs/patches/) are applied on top:
`darwinboot-kebab.patch`, rebased to DarwinBoot `28bf7ae` and applied by the
firmware preflight to the component, and `unixnu-bootimg-dtb.patch`, rebased to
upstream main `6a8a363` (still applies to the current `ccd2dc1`; the local Linux fork already carries it) and applied by hand to the UniXNU checkout because
upstream main only appends the device tree to the kernel while the OnePlus 8T
ABL requires the header dtb field. The board's `[firmware]` patch is
`mu-basecore-kebab.patch`, rebased to `mu_basecore` `e6a6ed8`; the device
`feeds.toml` overrides the framework's older `edk2` source to that commit so
the firmware and Mu-Silicium's `Common/Mu` submodule match. The board's XNU
series also carries
`patches/xnu/10063-kebab-ufs-normal.patch` for the normal UTRL path.
See the [packaging script](https://unixnu.com/porting/packaging) page for the
fixed steps and the `board.toml` keys.

## Boot image facts

Two details decide whether the panel shows anything, and both are expensive to
rediscover:

1. **The boot image's firmware FDT must be the handset's live device tree.** It
   keeps `cont_splash_region@9c000000` and its alias `cont_splash_memory`; ABL
   logs `ERROR: Could not get splash memory region node` without them and never
   hands the framebuffer over. The format-2 board DTS carries the splash node
   for the ADT, but it is not a firmware tree.
2. **Header v2, 4096-byte pages**, kernel = BootShim + `SILICIUM_UEFI.fd`,
   `kernel_offset 0x8000`, `tags_offset 0x100`, `dtb_offset 0x1f00000`; the
   payload is the Android ramdisk.

`fastboot boot` is rejected by ABL; flash to `boot_a` and reboot.

## Device values

| Item | Value | Source |
| --- | --- | --- |
| SoC | SM8250 (SD865) | live DTB |
| Debug UART | `0xA90000` (QUPv3 SE12, GPIO 34/35), 115200 8N1 | live DTB `earlycon=msm_geni_serial,0xa90000` |
| Framebuffer / splash | `0x9C000000`, 1080 × 2400, 32 bpp | live DTB `cont_splash_region@9c000000` |
| Panel | `oplus20828samsung_amb655x_1080_2400_cmd` (command mode) | live DTB |
| Touch | Synaptics S3908, i2c `0xa94000` addr `0x4B`, IRQ GPIO39, reset GPIO38 | live DTB |
| UEFI FD load region | `0x9FC00000`, `0x300000` | `Resources/Configs/kebab.toml` in `uefi-kebab` |
| GIC / timer | distributor `0x17A00000`, redistributor `0x17A60000` stride `0x20000`, virtual timer INTID 27, 19.2 MHz | live DTB, firmware log |
| `userdata` | 233,492,557,824 bytes (57,005,019 × 4096), first LBA 4,748,320 | `fastboot getvar partition-size:userdata`, KB2000 GPT |

## UFS notes

The storage bring-up is the reason this port exists; `docs/bring-up.md` keeps
every image and measurement. The short version:

- The PHY cannot be driven from XNU. A store to `REG_UFS_CFG1` never retires
  once the QSERDES PLL is reset, `phy+0x0d80` cannot be read, and UIC
  `DME_GET`/`DME_SET` wedge the controller. `KebabUfsClockDxe` in `uefi-kebab`
  runs `ufs_qcom_power_up_sequence()` instead, and that is what brought the
  link up.
- The firmware's `ArmSmmuDetach()` covers every stream except the display ones.
  `KebabUfsClockDxe` therefore opens the UFS stream IDs `0x0e0` and `0x4e0`
  through unused bypass context banks instead of `S2CR TYPE=BYPASS`. The kernel
  can write the same mapping again (`kebabsmmu=1`); Experiment C uses that with
  the dump-only firmware, while KebabUfsClockDxe's normal mode installs its own
  copy.
- The firmware no longer builds the EDK2 UFS stack or `QcomUfsDxe`; the adapter
  source stays for reference. The vendor `UFSDxe` is re-enabled in the current
  firmware fork `236f272` (first in `f3411f3`) and initializes the host/IOMMU;
  the dump-only Experiment B high read native `UTRLBA 0x9a12f000` /
  `UTMRLBA 0x9a130000` (K14 earlier saw `0x9a126000`). The open-source stack had
  installed and bound through platform callback phase 2, then failed at
  `DME_LINKSTARTUP` (`UCMDARG2` result `0x1` while HCS reported DP); a
  `SkipLinkStartup=TRUE` build dropped to 900E in the UEFI stage. The kernel
  driver owns the controller.
- The kernel path checks the SMMU as a real 36-bit interface (`SMMU IDR2=0x5111`);
  Experiment B high's dump-only native state read `scr0 0x2d0406`
  (`USFCFG=1`) and found no valid SMR for `0x0e0`/`0x4e0`, so the native UFS
  streams are detached. Experiment C maps them again with `kebabsmmu=1`. The
  first doorbell store retires after a bypass mapping, but the controller never
  clears `UTRLDBR` (`DBR=0x1`), and SMMU, ICE, CFG2/AH8 clock requests and GCC
  branches all read back ready. The RPMh TCS1 path is proven: all eight BCM
  votes (`SN7`/`SN0`/`SH0`/`MC0`/`ACV`/`SN11`/`SH4`/`CN0`) completed with
  `cmdst 0x10101` and `status 0x1`, with ACV using its enable mask. Experiment
  A's TUR-first test still ends at `DBR 0x1`, so NOP-first/TUR-first is no
  longer the open question.
- The `kebablowwin=1` path selects the firmware-reserved 0x94000000 window
  with explicit volatile word zeroing and no `dc civac`/`dc zva`. Experiment C
  carries the high-window image as the primary test and the low-window image as
  the `< 4 GiB` fallback; the old `kerneltest6` `bzero`/`dc zva` failure is no
  longer the active issue.

## License

BSD-2-Clause-Patent, matching UniXNU and Mu-Silicium. Vendor and Apple
binaries are not redistributed here; see
[`docs/provenance.md`](docs/provenance.md) and
[`proprietary-files.txt`](proprietary-files.txt).
