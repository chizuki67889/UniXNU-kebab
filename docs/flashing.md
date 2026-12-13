# Flashing kebab

Everything here runs from a normal fastboot session (`fastboot devices` must
print `2fec8ba6`). The bootloader is unlocked (`verifiedbootstate=orange`).

## What can be flashed where

| Image | Partition | Notes |
| --- | --- | --- |
| `boot.img` (BootShim + firmware volume + payload region) | `boot_a` | `fastboot boot` is refused by ABL for unsigned images; `boot_a` is 96 MiB (`0x6000000`) |
| payload FAT image | inside the firmware volume | raw FDF region at `0x00300000`, no partition is used; see `scripts/pack-bootimg.sh` |
| `userdata` image | `userdata` | destroys Android data, do it last |

## Where the images come from

`scripts/package.sh --os 17 --uefi ../uefi-kebab` writes, under
`out/kebab/ipados-17.7.11-21H461/kebab/` of the UniXNU checkout:

```
kernel/kernel.macho
payload/payload.img
boot/boot.img        <- flash this one
package.manifest.json
```

The `package` workflow uploads the same four files as the `images-17` artifact.
Before flashing, check the image is the one you mean:

```powershell
Get-FileHash unixnu-8t\out\<name>-boot.img -Algorithm SHA256
```

## Flash

```sh
fastboot flash boot_a out/kebab/ipados-17.7.11-21H461/kebab/boot/boot.img
fastboot reboot
```

On Windows the same two commands run through
`unixnu-8t\tools\platform-tools\fastboot.exe`.

Watch the panel: a DEBUG firmware build draws its log into the splash
framebuffer ABL leaves behind, and the first line is
`Project Silicium for OnePlus 8T`. `docs/log-capture.md` describes the capture
channels; `docs/bring-up.md` records what each image measured.

## Is it alive or crashed?

A boot that wedges the interconnect shows up as USB: the phone leaves fastboot
(`REMOVE USB\VID_18D1&PID_D00D`) and, if the SoC faults, reappears as the
Qualcomm crash port (`ARRIVE USB\VID_05C6&PID_900E`). Record it while flashing:

```powershell
Start-Process py -ArgumentList '-3','usb225.py','--seconds','200','--log','tmp\run-<name>.jsonl' -WindowStyle Hidden
```

`BASELINE` must list the device before the flash; `REMOVE` means the phone
rebooted; an `ARRIVE ... 900E` within a few tens of seconds is a crash, and no
`ARRIVE` at all means the kernel is still running. Photograph the panel either
way.

## Keep a way back

Keep a known-good image (the safe baseline is the one built with the firmware PHY
bring-up and no doorbell: `noBootLog247-S-boot.img`) and the stock pair:

```sh
fastboot flash boot_a stock-boot.img
fastboot flash vbmeta_a stock-vbmeta.img
```

## If the phone stops answering fastboot

* Hold power for 15 s, then hold **volume up + volume down + power** until
  `FASTBOOT MODE` appears. The bootloader comes back unless a flash was
  interrupted.
* `fastboot oem edl`, `oem reboot-edl`, `oem enter-edl` and `reboot edl` are all
  rejected by this ABL. EDL is only reachable while Android runs:
  `adb reboot edl`.
* With rooted Android the partitions that explain a failed boot can be read
  without EDL:

  ```sh
  adb shell su -c 'dd if=/dev/block/by-name/abl_log of=/sdcard/abl_log.img'
  adb pull /sdcard/abl_log.img
  ```

  `abl_log` holds the bootloader's own log, including
  `Could not get splash memory region node` and the AVB messages.

## Restore Android

The KB2000 9008 package restores the phone completely: `adb reboot edl` from a
running Android, then the MSM download tool with the package. The unlock
persists across a restore only if it was unlocked before.
