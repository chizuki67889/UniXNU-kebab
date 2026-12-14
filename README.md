# UniXNU kebab

Device support for the OnePlus 8T (KB2000), codename `kebab`, with Qualcomm
SM8250. The device profile selects
[UniXNU-sm8250-common](https://github.com/chizuki67889/UniXNU-sm8250-common).
One branch builds the iPadOS 17 profile; `--os 17` picks it.

## Structure

| Path | Contents |
| --- | --- |
| `porting.toml` | Subsystem inputs, findings, evidence and completion criteria (thirteen areas) |
| `board.toml` | Device configuration, component selection, donor IPSW, firmware, payload and boot-image parameters |
| `feeds.toml` | Pinned SM8250 source |
| `configs/kebab_defconfig` | Device kernel settings: device-tree platform, `ArmCpu`, native timer and PAN, source corecrypto and pthread. Device drivers the patches reference resolve to the weak definitions in `scripts/kebab_stubs.c`; `CONFIG_XNU_NATIVE_UFS` is off because storage is the BSD driver |
| `dts/kebab.dts` | The board tree this unit runs: memory, CPU selection, peripherals and reserved regions |
| `patches/xnu/series` | Board patch series (`10063-kebab-bringup.patch`) |
| `proprietary-files.txt` | Firmware input paths, sources and hashes; nothing there is committed |
| `package/` | Device kit (`package/unixnu.toml`): boot menu configuration |
| `scripts/` | Archive builders, the ADT generator, image packers, patchers and `package.sh` |
| `docs/bring-up.md` | Chronological hardware measurements and the images they produced |
| `docs/provenance.md` | What is deliberately absent from this repository and how derived data is licensed |
| `docs/patches/` | Firmware-side patches, including the UFS bring-up delta applied to `uefi-kebab` |
| `unixnu.lock` | Source pins written by `unixnu fetch` |

## Status (2026-12-13)

Tested on a KB2000 (12+256, unlocked). Hardware observations are in
`porting.toml`, the device record page and `docs/bring-up.md`.

| Area | State |
| --- | --- |
| Firmware, boot menu, payload volume, DarwinBoot | verified on hardware; the boot image carries the phone's own live device tree |
| Kernel build | `scripts/package.sh` builds it on a macOS runner; the `package` workflow runs the same command from this repository |
| UFS PHY, link and host | up: `KebabUfsClockDxe` runs the vendor QMP v4 sequence in firmware and reports `pcs raw 1 ready 1 at 0 ms`; the host reads `HCS 0x1cf` with `utrlrdy`, `utmrrdy`, `uicrdy` set and no error, UIC `DME_LINKSTARTUP` returns `IS 0x0`, and both request lists are installed |
| First UFS command | blocked: the first doorbell's descriptor fetch wedges the interconnect (`0x05C6/0x900E`). The layer upstream has and this port does not is the `ufs-ddr` interconnect vote (`icc_set_bw`) in `ufs_qcom_icc_init()` |
| BSD init and root | `bsd_init` is reached and the boot continues to `mountroot`; `IOFindBSDRoot` waits for the root device, which is the blocked UFS command above |
| Display, touch, GPU, Wi-Fi | not started; the defconfig keeps those drivers off |

Directions already ruled out on hardware, with the images that show it, are
listed in `docs/bring-up.md`: kernel-side `REG_UFS_CFG1` writes, `phy+0x0d80`
reads, UIC DME commands, DMA-window placement and the SMMU stream detach.

## Development record

Maintain [`porting.toml`](porting.toml) with every subsystem change. It records
hardware, configuration, procedures, findings, evidence and completion criteria
for thirteen areas. The documentation site renders this record; maintainers and
agents follow the [same guide](https://unixnu.com/porting/records). The
`Porting record` check validates structure, component coverage and updates to
findings or evidence for changed code:

```sh
# from a UniXNU checkout
python3 scripts/porting-record.py check --device ../UniXNU-kebab
```

Owner split: this repository owns board wiring, the device tree, firmware
selection, partition layout and packaging. Shared SM8250 resources belong to
[UniXNU-sm8250-common](https://github.com/chizuki67889/UniXNU-sm8250-common);
the UEFI firmware tree is
[uefi-kebab](https://github.com/chizuki67889/uefi-kebab), a Mu-Silicium fork
that carries the kebab platform package.

## Build

One command builds everything: dependencies, preflight, patches, kernel,
package, firmware, payload, boot image and the manifest.

```sh
UNIXNU_UNIQUE_CHIP_ID=<8 hex digits> scripts/package.sh --os 17 --uefi ../uefi-kebab
```

- The seed is the platform seed of the device, eight hex digits. It is baked
  into the images and stored in no repository; CI reads it from the
  `UNIXNU_UNIQUE_CHIP_ID` secret.
- Firmware inputs that are not in any repository are listed in
  [`proprietary-files.txt`](proprietary-files.txt): the handset's live device
  tree, the IPSW members the OS profile pins, and the `xbl`-extracted UEFI
  drivers the platform package references.
- Outputs land under `out/kebab/<profile>/<config>/` of the UniXNU checkout:
  `boot/boot.img`, `payload/payload.img`, `kernel/kernel.macho` and
  `package.manifest.json`.
- `--check` stops after deps, preflight and patches, which is the only part
  that runs without a macOS host; it is the quickest way to confirm the
  configuration still resolves.

Images are built on the machine that owns the phone: a clean rebuild takes about
40 minutes (the kernel step dominates) and changing only boot arguments reuses
everything and finishes in a few minutes. The repository carries the official
`package` workflow (manual dispatch on a macOS runner, with the seed in the
`UNIXNU_UNIQUE_CHIP_ID` secret) and the official `Porting record` check, which
runs on push and pull request.

The build checkout is upstream UniXNU `main` (`46e73313`) with the components it
pins. Two patches in [`docs/patches/`](docs/patches/) are applied on top:
`darwinboot-kebab.patch`, applied by the firmware preflight to the DarwinBoot
component, and `unixnu-bootimg-dtb.patch`, applied by hand to the UniXNU
checkout because upstream main only appends the device tree to the kernel while
the OnePlus 8T ABL requires the header dtb field.
See the [packaging script](https://unixnu.com/porting/packaging) page for the
fixed steps and the `board.toml` keys.

## Boot image facts

Two details decide whether the panel shows anything, and both are expensive to
rediscover:

1. **The DTB must be the phone's own live device tree.** The tree shipped with
   Mu-Silicium has no `cont_splash_region@9c000000`, so ABL logs
   `ERROR: Could not get splash memory region node` and never hands the
   framebuffer over: the panel stays on the stock boot logo. Dump the live tree
   and pass it to `--dtb`.
2. **Header v2, 4096-byte pages**, kernel = BootShim + `SILICIUM_UEFI.fd`,
   `kernel_offset 0x8000`, `tags_offset 0x100`, `dtb_offset 0x1f00000`.

`fastboot boot` is rejected by ABL; flash to `boot_a` and reboot.

## Device values

| Item | Value | Source |
| --- | --- | --- |
| SoC | SM8250 (SD865) | live DTB |
| Debug UART | `0xA90000` (QUPv3 SE12, GPIO 34/35), 115200 8N1 | live DTB `earlycon=msm_geni_serial,0xa90000` |
| Framebuffer / splash | `0x9C000000`, 1080 × 2400, 32 bpp | live DTB `cont_splash_region@9c000000` |
| Panel | `oplus20828samsung_amb655x_1080_2400_cmd` (command mode) | live DTB |
| Touch | Synaptics S3908, i2c `0xa94000` addr `0x4B`, IRQ GPIO39, reset GPIO38 | live DTB |
| UEFI FD load region | `0x9FC00000`, `0x4600000` | `Resources/Configs/kebab.toml` in `uefi-kebab` |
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
- The firmware's `ArmSmmuDetach()` covers every stream except the display ones,
  so the UFS stream ids `0x0e0` and `0x4e0` are re-opened as bypass.
- What remains is the data path. Upstream votes maximum bandwidth on the
  `ufs-ddr` interconnect before initialising the controller; this port has no
  RPMh/ICC path yet, and that is the next piece of work.

## License

BSD-2-Clause-Patent, matching UniXNU and Mu-Silicium. Vendor and Apple
binaries are not redistributed here; see
[`docs/provenance.md`](docs/provenance.md) and
[`proprietary-files.txt`](proprietary-files.txt).
