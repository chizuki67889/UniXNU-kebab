# kebab bring-up (measured on hardware)

**How to read this record.** It is an append-only chronological log: each dated
section states an image, what was measured on the phone, and what it excluded.
The measurements below were taken against the retired `old-fw` framework (tag
`archive/old-fw-2026-12-kebab` in the UniXNU checkout); on 2026-12-14 the build
environment moved to upstream UniXNU `main` (`46e73313`) with the components it
pins, and `docs/patches/` carries the kebab-side patches that go on top.
Earlier sections describe states that no longer exist (the binary-GIC stub, the
checkpoint ring, the old-fw kernel); keep them as history, not as instructions.
The authoritative summary of where the port stands is
[`porting.toml`](../porting.toml), and the repository overview is
[`README.md`](../README.md).

## State on 2026-12-19

This section is kept as the record of that point. The current state is in the
repository README/AGENTS and `porting.toml`; the latest measurements are the
dated sections at the end of this file.

The hardware tree and the ADT moved to the format 2 model: `dts/kebab.dts` now
includes the shared `UniXNU-sm8250-common/dts/sm8250.dtsi` (CPUs, PSCI, GICv3,
UFS host) instead of carrying the decompiled vendor tree, and the common ADT
generator builds `kernel.macho.adt` from that tree, the OS profile identity and
the board `[adt]` tables. The kernel reads the UFS host from `/arm-io/ufshc`
(`10063-kebab-adt-ufshc.patch`). The payload moved from an FDF-embedded region
(KebabRamDisk) to the standard initrd handoff: the FD is the 3 MiB FVMAIN only
and the payload is the boot image's Android ramdisk, published by
UniXNURamDiskDxe through the SEC entry-argument HOB.

The build environment is upstream UniXNU `main` `d85c45e8` (2026-12-19 sync) with
the components it pins; the firmware fork is `uefi-kebab` `35b4ab2` (Mu-Silicium
upstream `01ab3b32` merged), which adds the EDK2 UFS stack and `QcomUfsDxe` and
removes the failing vendor `UFSDxe`.

**Boot image (2026-12-18/19).** The format 2 boot image's firmware FDT must be
the handset's live device tree, not the compiled format-2 hardware tree: the
firmware preflight copies `.cache/firmware/live.dtb` (787,882 B, sha256
`8ba6ed34...`) to `device-tree/firmware.dtb`. With that tree, the new kernel +
3 MiB FD + uefi-chunks ramdisk image (`v-olddtb.img`, sha256 `65d43b4e...`)
reaches the UniXNU menu and lists the xnu entry. The same build with the
1,837-byte format-2 `hardware.dtb` (`format2-boot.img`, sha256 `da0cf4d7...`)
returns to fastboot; the Mu-Silicium `Resources/DTBs/kebab.dtb` tree (912,906 B,
sha256 `1ec75ba9...`) also returns to fastboot. The old-fw images
`noBootLog251-A-boot.img` and `noBootLog247-S-boot.img` boot when flashed
directly. The earlier 2026-12-14 rejection runs and the 2026-12-18 baseline
failure on 247-S after `set_active` were superseded by these direct-flash
results.

**XNU (2026-12-19).** Selecting xnu on the upstream-sync build starts the
source-built kernel (`2d093b3c...`) with the format-2 ADT. In the run where no
UTRL doorbell was attempted it reaches `bsd_init` and `vfs_mountroot` and then
loops on the UFS root (`KEBAB UFS: root unavailable: 22`, `bdswp: open failed 19
for dev 0x6000000`, `cannot mount root, error = 19`); no panic is visible. The
current normal UTRL image (`251b7a17...`, below) stops earlier at `KEBAB UFS:
MARK_PRE ringing slot 0` and the handset drops to 900E. The missing `ufs-ddr`
interconnect vote remains the next gate after confirming the UEFI UFS stack.

**UFS data path (2026-12-19, later).** The firmware fork now builds the EDK2 UFS
stack (`QcomUfsDxe` + `UfsPassThruDxe`/`ScsiBusDxe`/`ScsiDiskDxe`) and removes
the vendor `UFSDxe`. The menu still boots, but both the diagnostic kernel and
the normal UTRL kernel still drop to 900E at the first doorbell. Whether the UEFI
stack binds/reads UFS is unconfirmed; it is not yet evidence about which layer
the doorbell wedge lies in. See the new section at the end.

### State before that (2026-12-13)

The PHY, the link and the host controller work: the firmware runs the vendor
`ufs_qcom_power_up_sequence()` and reports `pcs raw 1 ready 1 at 0 ms`, the host
reads `HCS 0x1cf` with `utrlrdy`, `utmrrdy`, `uicrdy` set and no error, UIC
`DME_LINKSTARTUP` returns `IS 0x0`, and the adopt path installs both request
lists.  The first doorbell's descriptor fetch still wedges the interconnect
(`0x05C6/0x900E`), and the layer upstream has that this port does not is the
`ufs-ddr` interconnect vote in `ufs_qcom_icc_init()`.  `bsd_init` and
`mountroot` are reached; `IOFindBSDRoot` waits for the root device that the
blocked command would provide.

Directions already closed off, each with the section that proves it: kernel-side
`REG_UFS_CFG1` writes (241-A), `phy+0x0d80` reads (242-A/243-A), UIC DME
commands (248-A..250-A), DMA-window placement (246-A), SMMU stream detach
(251-A).

## Index of dated sections

- 2026-10-24: first session - firmware boots, the menu works, UFS storage missing
- 2026-10-25: payload volume found, kernel hand-off reached
- 2026-10-25 (evening): the kernel runs — ExitBootServices was the wall
- 2026-10-26: the kernel reaches the console initialisation
- 2026-10-27: the kernel reaches the BSD layer
- 2026-10-28: 32 checkpoints in one page
- 2026-10-28 late: the DRAM flag page does not survive the reset
- 2026-10-29: IOKit bring-up, the device tree read and the probe chain
- 2026-10-30: IOKit initialisation passes, the stall moves to the commpage
- 2026-10-31: from IOKit to bsd_init, and the interrupt-controller circle
- 2026-11-01: old-fw CI, BSD UFS driver, and the timer stop
- 2026-11-02: source GICv3 from GFander and the console gap
- 2026-11-03: into bsd_init, and the IOFindBSDRoot wait
- 2026-11-04: the early-root build and the new-kernel regression
- 2026-11-04: no-early control and the probe-stub fragility
- 2026-11-08: early boot bisection
- 2026-11-09: QEMU entry fixture and the boot_args limitation
- 2026-11-22: 4 KiB early boot - three page-table bugs and the stage bars
- 2026-12-12 — build 218, first TEST UNIT READY
- 2026-12-13 — the PHY locks and the link comes up (from firmware)
- 2026-12-13 evening — DME is not available, and the data path is the only gate
- 2026-12-13 late — what upstream does, and the one gap that is left
 - 2026-12-18/19 — boot image firmware FDT and upstream sync
 - 2026-12-19 (later) — UEFI UFS stack and normal XNU UTRL flow

---

## 2026-10-24: first session - firmware boots, the menu works, UFS storage missing

Unit: OnePlus 8T `KB2000` (kebab, SM8250), 12+256, ColorOS 14, unlocked
(`verifiedbootstate=orange`), TWRP/Magisk available for diagnostics.

Result at the end of the session: **Mu-Silicium boots**, the UniXNU menu is
displayed, the keys work, and the firmware log is visible on the panel. UFS
block storage is still missing.

## Debug channel without UART

The panel is enough:

1. Build the firmware as **DEBUG** (`--target DEBUG`). `SiliciumPkg` then links
   `FrameBufferSerialPortLib`, so every `DEBUG()`/`Print()` call is drawn into
   the splash framebuffer that ABL leaves behind.
2. Flash, boot, photograph or record the screen. Each line is of the form
   `Loading driver at 0x... EntryPoint=0x... <name>.efi`, and a failing driver
   prints its `ASSERT` together with the source file and line.
3. To stop the picture from scrolling away, either paint a colour marker at a
   chosen place (a `for` loop over `0x9C000000` is enough) or spin forever after
   printing.

A UART console also exists (`0xA90000`, GPIO34/35, 115200 8N1) and the 2023
`UARTSerialPortLib` can be ported back into the current tree, but the hardware
adapter was not available; everything below was found through the framebuffer.

## The three fixes that made it boot

### 1. Use the phone's own DTB in the boot image

Symptom: black screen, back to fastboot after ~8 s, no firmware output at all.

Evidence from the ABL log (`abl_log` partition, readable with a root shell):

```
Load Image boot_a total time: 101 ms
avb_slot_verify.c:245: ERROR: boot_a: Hash of data does not match digest in descriptor.
ERROR: Could not get splash memory region node
```

`Mu-Silicium`'s `Resources/DTBs/kebab.dtb` lacks the reserved splash region, so
ABL does not pass the framebuffer on. The live device tree
(`cont_splash_region@9c000000`, alias `cont_splash_memory`) has it. Passing the
live DTB as `--dtb` changes the behaviour immediately: the phone stops falling
back to fastboot.

### 2. Disable the APSS watchdog at SEC entry

ABL arms the APSS watchdog; any later fault resets the phone, which wipes the
framebuffer before it can be read. Writing zero to `APSS_HM + 0x410000 + 0x8`
(`0x17C10008`) at the start of `SecEntry` keeps the last frame on screen.

### 3. UFS driver: assert, then a silent failure

With the current vendor drop the driver prints:

```
Loading driver at 0x... UFSDxe.efi
ufs_error_log: 0x0
ASSERT_EFI_ERROR (Status = Device Error)
ASSERT UFS.c *1004: ...
```

Two things were tried:

* `ConfigurationMapLib.c`: `EnableUfsIOC` changed from `0` to `1` (the value
  `aliothPkg` uses). The assert disappears — the driver now fails quietly.
* The 2023 drop ships `UFSDxe.patched.efi` (8 bytes differ) and its `UFSDxe.inf`
  points at it. With the patched binary the assert is also gone.

Neither produces a block device. `FsProbe` (a small DXE driver that reports
`LocateHandleBuffer` results as coloured bands on the panel) says:

```
block devices: 0
file systems:  0
```

so UniXNU never sees a volume and falls back to its built-in
`Config.c` menu (`Return to firmware`).

## What the firmware does do

* SEC, PEI and DXE run; the graphics console, the key driver and BDS work.
* The UniXNU menu is drawn and accepts input.
* `fastboot oem edl`, `oem reboot-edl`, `oem enter-edl` and `reboot edl` are all
  rejected by ABL. `adb reboot edl` works, but only while Android is running, so
  EDL cannot be reached after a firmware crash and RAM contents cannot be read
  back. The partitions below were dumped with a root shell instead.

## Useful partitions

| Partition | Use |
| --- | --- |
| `abl_log` (16 MiB) | ABL's own boot log; holds the last few boots |
| `misc` (1 MiB) | bootloader control block (slot, boot reason) |
| `kernel_log` (32 MiB) | last kernel log buffer area |
| `vm-system_a/b` (128 MiB) | unused without a VM; used here for payload experiments |
| `oem_cust1_a/b` (1 GiB) | spare OPPO partitions |

## Next steps

1. Make `UFSDxe` produce a block device: compare the UFS PHY/clock setup with a
   tree where kebab works, or check whether the driver needs a different
   `ConfigurationMapLib` entry (`UfsSmmuConfigForOtherBootDev`,
   `SecPagePoolCount`).
2. Once a volume exists, put the payload FAT image on it: UniXNU scans all
   `SimpleFileSystem` handles for `\EFI\UniXNU\unixnu.toml`, so any partition
   with that file works.
3. Then the `xnu` entry in `package/unixnu.toml` can load `Payloads/kernel.macho`
   with its `kernel.macho.adt` sidecar.

## 2026-10-25: payload volume found, kernel hand-off reached

### What works

- Mu-Silicium UEFI boots on the device from `boot_a` with the phone's own live
  device tree. The Mu-shipped `kebab.dtb` has no `cont_splash_region@9c000000`
  node, so ABL refuses to hand the framebuffer over and the screen stays black.
- The UniXNU menu appears and lists the entry generated from `board.toml`
  instead of the built-in fallback menu, which means the payload volume was
  found, partitioned and mounted.
- DarwinBoot exits boot services and prints the hand-off log with the kernel
  virtual base, physical base, boot args, video geometry and CPU state.

### Payload delivery

The payload is a raw FDF region at `0x00300000` (FD base `0x9FC00000`), published
by `drivers/KebabRamDisk` as a `EFI_BLOCK_IO_PROTOCOL` device with a vendor
device path so `PartitionDxe` binds and `FatPkg` mounts it. Two alternatives fail
on this board:

- payload as an FFS file: the FFS size field is 24 bits, a 64 MiB payload cannot
  be expressed;
- `RamDiskDxe` + `EFI_RAM_DISK_PROTOCOL`: `Register` returns
  `EFI_INVALID_PARAMETER` because it requires page-allocated memory.

### Framebuffer console

`FrameBufferSerialPortLib` handled `\n` and `\r` but ignored `\f`. DarwinBoot
starts its hand-off log with a form feed, so the log continued from wherever the
firmware log stopped and the left half of every line was cut off. Handling `\f`
as "clear the screen and home the cursor" makes the hand-off log readable from
the first line, which is how the kernel base and video geometry above were read.

The stride must stay `(FB_WIDTH - FONT_WIDTH * FontScale) * FB_BPP`: that is the
advance from one glyph row to the next same column, not the scanline length.
Using `FB_WIDTH * FB_BPP` there shears every glyph.

### Kernel load address

DarwinBoot used to take the first conventional-memory run that fits, which is
`0x7D000` on this board. The kernel then faulted during `_arm_init` before
`_machine_startup` (the stage bars never appeared and no reset probe fired).
The window is now taken at `0x40000000` and above; the kernel lands at
`0xC007C000`.

### Where it stops now

`DARWINBOOT: hand-off to the kernel` is printed, `entry words 14000BF5` confirms
the patched entry instruction, and then the screen stays black. The green bar
that `DarwinEnter` paints after `ExitBootServices` has never been observed,
which suggests the hand-off itself may not complete rather than the kernel
faulting later. `ExitBootServices` is retried 16 times with each result logged.

### Device repository state

`dram_size` and the `/memory` node in `dts/kebab.dts` are both restricted to the
first contiguous DRAM chunk (`0x80000000`, `0x39900000` bytes). The real map is
three discontiguous ranges and the ADT generator only accepts one.
## 2026-10-25 (evening): the kernel runs — ExitBootServices was the wall

The kernel had never executed. `DarwinEnter` never ran, so every kernel-side
probe (stage bars, panic screen, timed resets) was inert. The wall was
`ExitBootServices`.

### Finding

`CoreExitBootServices` notified 17 exit-boot-services callbacks and then never
returned. A frame buffer marker placed immediately after the notification and
before the memory-protection teardown never appeared, and a marker drawn after
`gBS->ExitBootServices` returned never appeared either, so the hang was inside
the notification phase.

Skipping the callbacks one index at a time did not help; skipping **all** of them
did. With `SKIP_ALL` in `CoreNotifySignalList` the sequence completes:

```
ExitBootServices ✅ → DarwinEnter (green band) ✅ → XNU entry (blue bar) ✅
→ MMU enabled ✅ (proved by the 6 s timed reset) → _machine_startup ✅
→ _machine_conf ⏳ hangs here
```

The boards that already boot (umi, lemonades, 13T) do not need this, so one of
the 17 callbacks is specific to this firmware build. XNU does not need them:
capsule locking, console teardown and the like are boot-service concerns.

### Bisect results (each with a build and a flash)

| Probe | Result |
| --- | --- |
| 17 EBS callbacks, unchanged | hang, no marker after the notifications |
| skip callback 17 of 17 | hang |
| `CapsuleRuntimeDxe` EBS handler returns immediately | hang |
| remove `RamDiskDxe` | hang |
| remove the whole USB stack (9 drivers) | hang |
| remove `SimpleTextInOutSerial` | hang |
| GIC spurious-interrupt mask patch | hang |
| **skip all 17 callbacks** | **passes** |

### Where it stops now

`_machine_conf` in `_machine_startup` hangs. That function builds the platform
expert, which walks the ADT. Our generated ADT has an **empty `arm-io` node** —
no uart, pmgr or interrupt-controller children — which is the next thing to fix.

### Firmware changes that made the kernel reachable

- `CoreNotifySignalList`: `SKIP_ALL` guard (see `docs/patches/mu-basecore-kebab.patch`)
- `DarwinEnter`: the green bar is cleaned out of the data cache before the branch
- DarwinBoot: the kernel window moves to DRAM (>= 0x40000000) and the request is
  3 GiB so `arm_vm_init`'s early I/O page tables fit
- ADT: `dram-base`, `dram-size` and `darwinboot-memory-size` all `0xC0000000`
## Kernel progress probes

`board.toml` can install a reset probe in the kernel instead of a screen bar:

```toml
entry_probe_reset_delay = 6
entry_probe_reset_after = "_machine_conf"    # symbol that must return
entry_probe_reset_in = "_machine_startup"    # function that calls it
```

The patched kernel waits six seconds after that call returns and resets with
PSCI SYSTEM_RESET. A reboot therefore means the probe point was reached; a still
screen means the hang is at or before it. Combined with the stage bars (blue at
entry, magenta before the MMU is on) this is the only signal available before
XNU has a console.

Measured chain with the current image:

| Probe | Result |
| --- | --- |
| stage 3 (just after the MMU enable) | reboot |
| after `_machine_startup` in `_arm_init` | still |
| after `_machine_conf` in `_machine_startup` | still |

So the kernel reaches `_machine_startup` and stops inside it, at or before
`_machine_conf` returns.
## The ADT only exports nodes marked `unixnu,adt-name`

`arm-io` stayed empty because the ADT generator exports **only** device tree nodes
carrying a `unixnu,adt-name` property; every other node is dropped. The working
umi port needs exactly one child there: the interrupt controller.

```dts
interrupt-controller@17a00000 {
    unixnu,adt-name = "intc";
    compatible = "arm,gic-v3";
    ...
};
```

The generated ADT then carries:

```
arm-io  ranges = base 0x17000000 size 0x1000000
  intc  compatible = "arm,gic-v3"
        reg = 0xa0000 + 0x10000 (distributor) and 0xa60000 + 0x100000 (redistributor)
        redistributor-stride = 0x20000
        #interrupt-cells = 3
```

Registers are emitted as offsets from the `arm-io` window, so `0xa0000` resolves
to the GIC distributor at `0x17a00000` and `0xa60000` to the redistributor at
`0x17a60000`. Add `unixnu,adt-name` to any further node the kernel has to see.
## XNU's device tree lookups

`arm-io/intc` alone was not enough. The ports that reach userspace name the
interrupt controller by property, not by node name:

```c
SecureDTFindEntry("interrupt-controller", "master")   /* finds the PIC */
pe_arm_map_interrupt_controller()                     /* also wants a timer node */
```

So the generated ADT now carries `arm-io/gic` with
`interrupt-controller = "master"`, `virtual-timer-intid = 27`, an
`arm-io/timer` node, and `/pram` plus `/chosen/embedded-panic-log-size` for the
panic log. Without them `ml_init_timebase` never runs and the kernel stops in
`_machine_conf` before it can print anything.

The builder is patched rather than the payload: `docs/patches/unixnu-adt-nodes.patch`
adds `_inject_xnu_nodes` to `scripts/unixnu/devicetree.py`, so every payload
build produces the complete tree.
## 2026-10-26: the kernel reaches the console initialisation

The probe chain now walks the kernel one call at a time. Each step below is a
device measurement: the patched kernel waits six seconds after the probe point
and resets, so a reboot means the point was reached and a still screen means the
hang is at or before it.

| Probe point (in `_arm_init` unless stated) | Result |
| --- | --- |
| after the MMU enable | reboot |
| after `arm_vm_init` | reboot |
| after `kernel_startup_initialize_upto` | reboot |
| inside the second `PE_init_platform` — after `pe_arm_init_interrupts` | still |
| inside `pe_arm_init_interrupts` — before `ml_io_map` | still |
| after `PE_create_console` | still |
| after `PE_create_console`, with the function itself patched to `ret` | **reboot** |

So the kernel gets through the early VM and the first platform initialisation and
stops in `PE_create_console` → `ml_io_map_wcomb`, which maps the framebuffer for
the text console. Replacing that function with a single `ret` (see
`scripts/patch-func-ret.py`) lets the kernel continue, so the hang is confined to
console creation and not to the boot path itself.

### Two pitfalls that cost several builds

- `_arm_init` calls `PE_init_platform` **twice**. A probe without
  `entry_probe_reset_occurrence` patches the first call only, so "the probe after
  `PE_init_platform` fired" and "the probe after the later call did not" are both
  true. Set the occurrence when bisecting a function with several call sites.
- The kernel clears the screen when it creates the console, so a black panel after
  the stage bars is expected from that point on and does not mean the kernel died.

### Device tree details XNU actually reads

The generated ADT now carries, beyond the tagged hardware:

| Property | Value | Why |
| --- | --- | --- |
| `arm-io/gic` `interrupt-controller` | `"master"` | `SecureDTFindEntry("interrupt-controller", "master")` |
| `arm-io/gic` `reg` | GIC distributor and redistributor, four 64-bit cells | mapped by `pe_arm_init_interrupts` |
| `arm-io/gic` `redistributor-stride` | one 32-bit cell (`0x20000`) | read as u32; an eight-byte property does not parse |
| `arm-io/gic` `virtual-timer-intid` | 27 | virtual timer interrupt |
| `arm-io/timer` | `device_type = timer`, `reg` inside the window | `pe_arm_map_interrupt_controller()` requires it |
| `/pram` and `/chosen/embedded-panic-log-size` | 1 MiB at `0x17F00000` | panic log |
| `cpus/cpu@N` `die-cluster-id` | 0 for the first four, 1 for the rest | topology |
| `/chosen` `dram-base`, `dram-size`, `darwinboot-memory-size` | equal values | kernel window |

The window is 4 GiB at `0x200000000` while the console hang is being cleared; the
earlier 3 GiB window at `0xC0000000` behaved the same, so the size is not the
cause.

### Next

1. Either restore a working console or keep the `ret` patch and continue the chain
   from `PE_init_printf`.
2. Add the kernel-side early console (the approach other Qualcomm ports use) so
   kernel output stops depending on the panel geometry.
## 2026-10-27: the kernel reaches the BSD layer

Continuing the same probe method, with one new tool: `scripts/patch-func-ret.py`
rewrites a single kernel function to `ret`, so a call that hangs can be skipped
without a console and without rebuilding the kernel.

### The chain, measured

| Point | Result |
| --- | --- |
| `PE_create_console` replaced by `ret` | kernel continues (reboot at the next probe) |
| `PE_init_printf`, `PE_init_cpu` | reboot |
| `_machine_conf` | reboot |
| `_vm_mem_bootstrap`, `_console_init`, `_sched_init` | reboot |
| `_kernel_thread_create` (first context switch follows) | reboot |
| `_device_service_create` | reboot |
| `_bootprofile_init`, second `_kernel_startup_initialize_upto` | reboot |
| any call inside `_bsd_init` | still |

So the kernel finishes the whole of `kernel_bootstrap` and enters `bsd_init`.

### Why the `_machine_startup` probe could never work

```
_machine_startup:
    bl  _machine_conf
    b   _kernel_bootstrap      ; tail call, no return
```

`_machine_startup` is four instructions and then branches into
`_kernel_bootstrap`, so a probe placed after that call is unreachable. Earlier
readings that treated `_machine_startup` as "returned or not" were measuring
nothing.

### The current stop: a `wfe` stall, not a fault

`_bsd_init` begins with `_platform_stall_panic_or_spin(4)`. That function tests a
platform stall mask; when the bit is set it appends one panic log record and then
loops on `wfe` forever:

```
ldr  x8, [stall mask]
tst  x8, x9
b.eq return
paniclog_append_noflush("...")
wfe
b    -4
```

The screen simply stops, which is exactly what was recorded. Every "stuck in
`_bsd_init`" reading is this single loop at the entry, which is also why skipping
`throttle_init` changed nothing: the stall happens before it.

Next: find what sets that mask bit (panic log availability is the first
candidate, i.e. the `pram` node and `/chosen/embedded-panic-log-size`), or skip
the stall function with the ret tool and see whether BSD initialisation proceeds.
## 2026-10-28: 32 checkpoints in one page

The reset probe answers one question per flash. The five blind rets
(`PE_init_iokit`, `kperf_init_early`, `ml_wait_max_cpus`,
`platform_stall_panic_or_spin`, `initialize_screen`) move the stop but do not
name it, so the next image carries all 32 questions at once.

`scripts/patch-xnu-log-probe.py` replaces 32 `bl` call sites in
`_kernel_bootstrap_thread` and `_bsd_init` with a stub that saves x0-x8 and LR,
writes one flag byte and tail-calls the original callee. The return address and
the argument registers are restored before the tail call, so the callee sees the
original call state. The stubs sit in the zero padding at the end of
`__TEXT_EXEC`, so the Mach-O layout and load address stay the same.

The probe writes `0xB9000010 + id` through `ml_phys_write_byte`. XNU closes its
identity map in `arm_vm_init`; the measured 3 GiB build loads the kernel at
physical `0xC007C000`, and the 4 GiB test window can only place it higher, so the
ring is below `gPhysBase` and outside managed memory. `ml_phys_write_byte` maps
the page through the uncached CPU copy window, writes it and unmaps, so the byte
reaches DRAM without a cache clean. `KebabBootLog` reads the verified ring
address, prints the set bytes and `last`/`next`, and clears the flags. The 8 MiB
ring header at `0xB9000000` remains reserved; stage 2 can add records at
`0xB9000010` when it replaces the flags.

The checkpoint table is in [`log-capture.md`](log-capture.md). The image built
for the next run is `out/logprobe-boot.img`; the device result is the next
measurement.

## 2026-10-28 late: the DRAM flag page does not survive the reset

The first logprobe image showed no flags, so the transport itself had to be
isolated before the checkpoint table could answer anything:

- `reset0`: `_PE_init_iokit` itself replaced by a PSCI reset -> the phone
  reboots, so the kernel really reaches checkpoint 0.
- `resetcave`: the checkpoint-0 call site branches to a cave that resets ->
  reboots, so `bl cave` and the cave fetch work.
- `helperreset` / `helperflush`: the helper and `Flush_Dcache` return, but the
  ring still reads `ff`.
- A temporary DarwinBoot colour band reports the actual `Address`: with the
  4 GiB window the kernel physical base is **A = `0x20007C000`**, higher than
  the 3 GiB build's `0xC007C000`.
- A one-stub BSS probe at `0x7B281B0` (a real `__DATA` BSS buffer) does a direct
  `strb 1`, `dc cvac`, `dsb`, then PSCI reset. It reboots, but the next reader
  still sees no prefix.

The store and reset execute (the reset follows them); the most consistent
explanation is that the boot chain reinitialises normal DRAM, so the flag page
does not carry across the reset. The `0xB9000010` ring, the `0xC0001000`/
`0x200001000` DRAM probes and the BSS page all fail the same way.

The **pram** page at `0x17F00FE0` is the panic-log page that is designed to
survive the reset. UEFI leaves it unmapped; a reader that adds the page to the
GCD and sets it uncached (`gDS->AddMemorySpace`,
`gDS->SetMemorySpaceAttributes`) plus a one-stub
`ml_phys_write_byte(0x17F00FE0, 1)` + reset image were built as
`out/prammap-boot.img` (SHA-256
`94bdad575f2beabee005027fc2ab54565ab379c0b58c51469b61e0efef6a95a6`). The device
result is pending. If the pram one-stub reports `last=0`, move the 32 stubs from
the ring to the pram bytes.

Separately, the current firmware has **no UFS block device**: `UFSDxe` is
disabled (vendor assert), `ScmDxeLA` is present, `TzDxeLA` is disabled and
`SdccDxe` is present. SDCC does not replace UFS, so there is still no
userdata/root volume.

## 2026-10-29: IOKit bring-up, the device tree read and the probe chain

### Where the kernel stops

The kernel runs `kernel_bootstrap`, the scheduler, the bootstrap thread and the
core services, and enters `PE_init_iokit`. With `PE_create_console`, `vcattach`,
`vc_progress_initialize` and `PE_get_default` replaced by a bare `ret` it reaches
`_InitIOKit` and stops inside `IOPlatformExpertDevice` startup. The last proven
checkpoint is the allocation of the root nub, the first unproven one is its
constructor.

### The bring-up kernel is reproducible

The kernel used for every probe below is the CI Mach-O with exactly four
functions replaced by a `ret`:

| Function | Why it is skipped |
| --- | --- |
| `PE_create_console` | blocks in `ml_io_map_wcomb` while mapping the framebuffer at `0x9C000000` |
| `vcattach` | the virtual console attaches to the same unmapped framebuffer |
| `vc_progress_initialize` | the progress bar needs that mapping too |
| `PE_get_default` | reads platform defaults from `/options` before the tree is usable |

`tools/patch-func-ret.py` writes one `ret` per symbol. The clean CI kernel plus
those four patches is
`sha256 db666dcf2b930fac1ed5da95accf2a4ed5f9e6c780ab7445284bbcbeedcc7d96`,
the `kernel-novc3.macho` this session builds from. The entry probe has to be
applied to that un-probed kernel: `patch-xnu-entry-probe.py` refuses a kernel
whose cave padding is not empty, so every experiment starts from the same four
patches.

### The constructor is not the stall

`__ZN22IOPlatformExpertDeviceC1Ev` (`0xfffffff0078dcb2c`, `0x44` bytes) contains
no loop, no indirect call and no lock. It chains the base constructors, stores
the vtable and bumps the metaclass instance count:

```
mov  x19, x0
adrp x20, 0xfffffff007af02d0          ; &gMetaClass
bl   IOService::IOService(OSMetaClass const*)   ; -> IORegistryEntry -> OSObject
add  x8, 0xfffffff0071bd408           ; __ZTV22IOPlatformExpertDevice + 0x10
str  x8, [x0]                         ; vptr
bl   OSMetaClass::instanceConstructed()         ; atomic increments, meta chain
mov  x0, x19
ret
```

The `IOService`, `IORegistryEntry` and `OSObject` constructors are the same shape
(store a vtable, set the retain count to one), so a stall in the constructor
would have to be a fault.

`_InitIOKit` then stores the object in `gRootNub` and calls the virtual
`IOPlatformExpertDevice::init(void *)` through vtable slot `+0x540`
(`0xfffffff0071bd948` -> `0xfffffff0078dcbb8`). That function is the first code
that reads the device tree:

```
IOPlatformExpertDevice::init(void *dtRoot)          ; 0xfffffff0078dcbb8
  cbz  x1, super::init()                            ; no tree at all
  bl   IODeviceTreeAlloc                            ; 0xfffffff00788b370
  cbz  x0, super::init()                            ; tree could not be built
  br   IOService::init(from, plane)                 ; 0xfffffff0078960b8, tail call
```

`IODeviceTreeAlloc` makes the device-tree plane, interns the property symbols,
looks up `/chosen/memory-map`, builds an `IORegistryEntry` for every node,
attaches them and then walks the new plane for interrupt sharing.

### The ADT handed to the kernel

The payload carries `kernel.macho.adt`, an Apple device tree built by
`scripts/make-kebab-adt.py`. The one delivered for these runs is 13,980 bytes
with 21 nodes, 122 properties and a maximum depth of two:

```
device-tree
├ chosen (memory-map, manifest-properties)
├ cpus (cpu0..cpu7)
├ psci
├ arm-io (gic, timer)
├ defaults
├ options
├ product
└ pram
```

A tree this small cannot make a walk loop, so a stall inside
`IODeviceTreeAlloc` would be a lock or a fault rather than an endless loop.

### Checkpoints proven on hardware

Each run installs one checkpoint and reads the panel: after the entry bars a
reboot at the configured delay means the call site was reached and the callee
returned. Checkpoints that pass today:

| Checkpoint | What it proves |
| --- | --- |
| `IOLibInit` | the IOKit pageable submap and lock group exist |
| `OSlibkernInit` | the C++ constructors ran, including `iokit_post_constructor_init` |
| `IOMachPortInitialize` | the mach port layer is up |
| `OSSymbol::withCStringNoCopy` | symbol interning works |
| `OSSet::withObjects` | container allocation works |
| `interruptAccountingInit` | the interrupt accounting lock exists |
| `IOPlatformExpertDevice::new` | the root nub allocation returned |

### The probe recipe

`board.toml [payload]` drives it:

```toml
entry_probe_reset_delay = 6
entry_probe_reset_after = "__Z17IODeviceTreeAllocPv"       # symbol whose call is watched
entry_probe_reset_in = "__ZN22IOPlatformExpertDevice4initEPv"  # function that makes the call
```

The patcher replaces the selected `bl` with a branch to a cave that performs the
call, counts six seconds of the 19.2 MHz counter and issues PSCI
`SYSTEM_RESET`. One flash therefore answers exactly one question, and the answer
is the presence or absence of a reboot, not a colour.

### Two traps found the hard way

- `debug=0x144` enables a debug branch that calls `SecureDTLookupEntry` on
  `/chosen/iBoot`; the phone stalls there before any IOKit code. `debug` must
  stay out of `kernel_args`.
- `cpus=1`, and `ret` patches on `ml_wait_max_cpus`, `kperf_init_early` and
  `platform_stall_panic_or_spin`, do not change the current stall.

### Build and flash chain

```
./unixnu build payload --uefi ~/Mu-Silicium --kernel kernel-novc3.macho \
    --unique-chip-id 0123456789abcdef
python3 scripts/pack-payload-mbr.py out/.../payload/payload.img <name>-payload-mbr.img
# kebab.fdf: FILE = <name>-payload-mbr.img at 0x00300000
./unixnu build firmware --uefi ~/Mu-Silicium
./unixnu bootimg --uefi ~/Mu-Silicium --dtb desktop-kebab.dtb --ramdisk none -o <name>-boot.img
fastboot flash boot_a <name>-boot.img
```

The payload is a 64 MiB FAT32 volume that must be wrapped in an MBR disk: the
firmware publishes the raw region at `0x00300000` and `PartitionDxe` only
creates a partition child when a partition table is present, so the FAT volume
sits behind a type `0x0c` partition at LBA 2048
(`scripts/pack-payload-mbr.py`). The boot image must carry the phone's live
device tree; the images here use `desktop-kebab.dtb`
(`sha256 8ba6ed34b8396102eac4d95769c56317aece50cf95b69cd3d98aa8353b27f293`),
because the 11 MiB raw dump has trailing data and fails the totalsize check.

### Where it stops now

The next checkpoint is placed after the `IODeviceTreeAlloc` call inside
`IOPlatformExpertDevice::init`. A reboot means the constructor returned and the
device tree read completed, which moves the stall into `IOService::init`
(`attachToParent` and the registry lock) or into `ConfigureIOKit` and
`configureDefaults`. A stop means the stall is inside `IODeviceTreeAlloc`.
## 2026-10-30: IOKit initialisation passes, the stall moves to the commpage

### The gic interrupts property was the IOKit blocker

Bisecting `IODeviceTreeAlloc` with the entry probe narrowed it to the interrupt
mapping loop: the checkpoint after the tree walk (`getRegistryRoot`) and after
`IORegistryIterator::iterateOver` both fired, the one after `IODeviceTreeAlloc`
did not. The only node with an `interrupts` property was the GIC, and the ADT
carries a plain `phandle` while IOKit registers and resolves `AAPL,phandle`.
`IODTFindInterruptParent` therefore returned NULL and
`IODTGetICellCounts(NULL)` dereferenced it - the bootloader shows a CPU
exception screen after enough of those resets.

Leaving `interrupts` off the gic node in `dts/kebab.dts` clears the whole IOKit
stage: `IODeviceTreeAlloc`, `IOPlatformExpertDevice::init`, `IOService::init`,
`attach`, `InitIOKit` and `ConfigureIOKit` all return. The proper fix is for the
ADT generator to emit `AAPL,phandle`.

### The bring-up kernel is now six patches

`PE_create_console`, `vcattach`, `vc_progress_initialize`, `PE_get_default`,
`initialize_screen` and `kperf_init_early` are replaced by a `ret`
(`sha256 9531eef048f30eba31d159194260e19044fec25b9cd605cbbb2c82ca997d1461`).

### Where it stops now

`kernel_bootstrap_thread` runs `PE_init_iokit`, `kernel_startup_initialize_upto(16)`,
`initialize_screen`, `vm_commpage_init`, `vm_commpage_text_init`,
`mac_policy_initmach`, `dtrace_early_init`, `sdt_early_init`,
`OSKextRemoveKextBootstrap`, `machine_lockdown`, `kernel_do_post`,
`PE_lockdown_iokit`, `vm_set_restrictions` and `kperf_init_early` before
`bsd_init`. Checkpoints show startup step 16 returning and the stall in
`vm_commpage_init`, inside `commpage_populate`.

## 2026-10-31: from IOKit to bsd_init, and the interrupt-controller circle

### The checkpoint chain that works

With IRQs kept masked and a handful of bring-up patches the whole
`kernel_bootstrap_thread` runs and `bsd_init` is entered:

```
PE_init_iokit            ✓
kernel_startup_initialize_upto(16)  ✓
initialize_screen        ✓ (ret)
vm_commpage_init/text    ✓ (ret)
mac_policy_initmach      ✓ (needs OSKextLog out of the way)
vnguard_policy_init      ✓
dtrace_early_init        ✓
sdt_early_init           ✓
OSKextRemoveKextBootstrap ✓ (ret)
mbuf_tag_init            ✓
machine_lockdown         ✓ (ret)
kernel_list_tests/do_post ✓ (do_post must return 0)
PE_lockdown_iokit        ✓ (ret)
vm_set_restrictions      ✓ (ret)
kperf_init_early         ✓ (ret)
bsd_init                 entered, does not return
```

Two things were learned the hard way:

- Checkpoints at or after `ml_set_interrupts_enabled(1)` never fire unless
  that call is replaced by a `nop`, so the bisection looked contradictory
  for a day.
- `kernel_do_post`'s return value is checked with `cbnz` before the `Assert`
  path at `0xfffffff007984414`; a plain `ret` leaves garbage in `x0` and the
  boot jumps straight to the panic.

### The devicetree GIC bug (fixed)

`pe_arm_map_interrupt_controller()` maps the controller as
`ml_io_map(soc_phys + *reg_prop, ...)`, where `soc_phys` is the arm-io window
base (`0x17000000`). The generator had added that base to the GIC and timer
`reg` values "because XNU does not add it back", which double-mapped both to
`0x2EA00000`. `_inject_xnu_nodes` now keeps the window offsets, so the ADT
says `reg = <0xa00000 0x10000 0xa60000 0x100000>` and the addresses resolve
to `0x17a00000` and `0x17a60000`.

### The circle that holds the boot

```
StartIOKitMatching
  -> IOPlatformExpertDevice::startIOServiceMatching
    -> IOWorkLoop::workLoop
      -> OSObject_typed_operator_new
        -> kalloc_type_impl_internal
          -> zalloc_ext(..., Z_NOFAIL)      retries forever
```

`Z_NOFAIL` cannot finish because the machine has one CPU, no interrupt
controller and IRQs masked, so a zone that needs to grow never does. And the
interrupt controller is what would break the circle: `ArmCpu::start()` (in
`drivers/ArmCpu/ArmCpu.cpp`) is where `prepareGic`/`mapGic`/`enableGic` run,
and `ArmCpu` is only started by IOKit matching.

So the GIC, the kext matching and the allocator are one dependency cycle. It
has to be broken at the GIC:

- Build the kernel with a GIC path that does not need matching (the generic
  `osfmk/arm64/gic_v3_irq.c` driver, which reads `/arm-io/gic` - the ADT now
  encodes exactly what it wants), or
- make `ArmCpu::prepareGic()` run before matching.

Either way the kernel has to be rebuilt, and the kernel comes from the macOS
CI build (`workflow_dispatch`, `kebab_defconfig`).


## 2026-11-01: old-fw CI, BSD UFS driver, and the timer stop

### Reproducible old-fw kernel

The `old-fw` branch now builds a kernel on the macOS runner with the build fixes
that the 407db1a source needs: corecrypto archive, `kern_exec` entitlement,
freezer condition, source pmap, non-Apple IOMMU/cache monitor, 4K bootstrap
capacity, pmap PA sync, pthread bootstrap, XnuPrelink sparse-index and the SDK
include/link paths. The workflow uploads `kernel-kebab-1`; the build artifact
used for the last tests is
`23c90f36f09ac622d62fdccbb4e5c99357d1720a63fe2c9bbacaa7e0079f5818`.

### BSD UFS driver

GFander's `bsd/dev/kebab_ufs.c` is now a normal `bsd/conf/files` entry with a
small `IOFindBSDRoot` hook. It uses the BSD `bdevsw` interface and does not use
the IOKit `IOBlockStorageDevice`/VerifiedRoot ABI. The root ADT node is:

```
/kebab-ufs  reg = <0x01d84000 0x30000>
```

The matching boot arguments are `rd=ufsroot0 ufsroot=userdata rootrw=0`
(`ufsrw=1` would allow writes). `kebab_ufs_rootdev` is linked in the kernel and
the driver source compiled cleanly; the remaining question is whether the kernel
reaches `IOFindBSDRoot` at all.

### What the panel measured

The framebuffer logger was extended with persistent colour markers:

| Colour | Meaning |
| --- | --- |
| cyan (top strip) | FB logger is alive |
| green | a `KEBAB UFS` line was printed |
| blue | `BSD root: ufsroot0` |
| red | `panic` / `Still waiting for root device` |
| yellow | `bsd_init` |
| magenta | `IOFindBSDRoot` / `Waiting on` |

On the tested images the top cyan strip appeared, so the logger worked. None of
the stage colours appeared: `bsd_init`, `IOFindBSDRoot` and `KEBAB UFS` were
never reached. The last kernel line was:

```
Unable to find vm tag ?+z for btlog
```

A GIC-only image (no framebuffer logger) showed the GIC progress bands: the
handler was installed and the first PPI-27 IRQ ran (magenta/cyan). The
heartbeat band then stayed static. Re-arming `CNTV_TVAL_EL0` and
`CNTV_CTL_EL0` after `rtclock_intr`, and a diagnostic run that skipped
`rtclock_intr`, both produced the same static result. The old
`kernel-novc3` with the same GIC/FB/bring-up patch also stopped at the same
point. The blocker is therefore the periodic timer tick/early allocator path,
not the UFS driver.

### Next

1. Fix the PPI-27 periodic timer (or route another timer source) so the early
   allocator can make progress; a UART on `0xA90000` would make this much faster.
2. Re-test `rd=ufsroot0` and read the green/blue markers; the UFS driver and ADT
   node are already in place.


## 2026-11-02: source GICv3 from GFander and the console gap

GFander's current kebab tree moved to a **source-level** GICv3 implementation
instead of a binary stub. The relevant reference is
`patches/xnu-8796-kebab/0031-gic-vtimer-kebab.patch` in
`GFander/UniXNU-kebab` (main `88da12a`): it defines `HAS_GIC_V3`, configures
Group 1 non-secure in `pe_fiq.c`, and dispatches Group-1 interrupts directly in
`sleh_irq` (virtual timer, SGI/IPI, other IRQs). That is the design we ported to
XNU 10063 as `patches/xnu/10063-kebab-gic-vtimer.patch`.

The patch adds:

- `HAS_GIC_V3`, `KEBAB_VTIMER_INTID`, redistributor stride and the GICv3
  register definitions to `pexpert/pexpert/arm64/BCM2837.h`;
- Group-1 setup and the `virtual-timer-intid` / `redistributor-stride` DT
  properties in `pe_fiq.c`, with a hardcoded `0x17A00000` / `0x17A60000`
  fallback and absolute-or-window-relative `reg` handling;
- the `sleh_irq` Group-1 branch, calling `rtclock_intr` for the virtual timer
  and `cpu_signal_handler` for SGIs;
- `kebab_vtimer_intid` in `protos.h`.

CI builds succeeded for the source-GIC kernel
(`af4c3262d6019892bbd94a8e22cf8cb8796332f97d42c0160eb6d677af5777bd`,
`88ef88464c7fecedd71716a689776dc4c88d93cd6ca1ac6069c9912c471408b0`). The
fork's Actions are disabled, so the builds run from the temporary
`stevedang67889/UniXNU-ci` snapshot.

On hardware the source-GIC images (`srcgic5`, `srcgic6`) show only cyan/blue/
magenta colour bars and no text. The framebuffer logger was made standalone (it
maps `PE_state.video` with `ml_io_map` and hooks `_kprintf`), so this is not the
old binary-stub scratch dependency. The next step is a direct marker or UART to
find where the source-GIC boot stops.

In parallel, the binary-GIC `ufsprobe2` image was built. It applies the old GIC
stub, keeps IRQs masked, and inserts a probe at the
`_IOFindBSDRoot -> _kebab_ufs_rootdev` call. A green band means the BSD root hook
is reached. The image was flashed; no green band 15 appeared, so `IOFindBSDRoot`
is not reached.



## 2026-11-03: into bsd_init, and the IOFindBSDRoot wait

The binary-GIC path now reaches `bsd_init`. The probes and the ret patches
found three deliberate stalls in sequence:

- `platform_stall_panic_or_spin(PLATFORM_STALL_XNU_LOCATION_BSD_INIT)` is the
  first instruction in `bsd_init`; it must return for anything else in
  `bsd_init` to run.
- `mac_policy_initmach` must return (the handoff already knew this).
- `PE_lockdown_iokit` must return.

With those three retted, the colour-band probe reaches band 14 (`bsd_init`)
and the full late chain through `kperf_init_early`.

Root is still blocked before `IOFindBSDRoot`. `IOFindBSDRoot` starts with
`IOService::waitForMatchingService(..., 30 s)`, which needs a timer timeout;
with the current interrupt path that timeout does not arrive. Replacing the
whole `IOService::waitForMatchingService` with `return 0` breaks earlier IOKit
and the kernel stops around band 3. Replacing only the `bl` at
`0xfffffff007923194` (the call inside `IOFindBSDRoot`) with `mov x0,#0`
produced the same early stop, so this needs a source-level change that moves
the `rd=ufsroot0` hook ahead of the wait, followed by a CI kernel build.

Next: patch `iokit/bsddev/IOKitBSDInit.cpp` so `rd=ufsroot0` calls
`kebab_ufs_rootdev` before `waitForMatchingService`, rebuild through the
`UniXNU-ci` mirror, and re-run the UFS probe.

A later probe retted `loopattach` and `inittodr` before the root probes; the
kernel then stopped around band 3, so that change was reverted. The current
tree keeps only the three verified `bsd_init` rets.



## 2026-11-04: the early-root build and the new-kernel regression

The source-level early root hook is now in
`patches/xnu/10063-kebab-ufs-early-root.patch` and in the pre-build series.
It parses `rd=ufsroot0` at the top of `IOFindBSDRoot` and calls
`kebab_ufs_rootdev` before `waitForMatchingService`.

Two CI kernels were built through the mirror:

- source-GIC + early-root (run `41827000358`);
- a binary-GIC variant with the source-GIC patch removed (`no-srcgic`
  branch, run `41829648091`).

Both new kernels stop much earlier than the old `kernel-base-ci`: `early4`
(new kernel + binary GIC + bring-up, no probes) reaches the GIC bands and
shows band 4, but no bsd_init/root bands. `early6` with only two probes
(`bsd_init -> IOFindBSDRoot` band 15, `IOFindBSDRoot -> rootdev` band 13)
also shows only bands 1-4.

The old `probe9` image (kernel-base-ci) still reaches band 14 on the same
phone, so the hardware and the old kernel are fine. The regression is in the
new kernel build, after the GIC setup and before bsd_init; the early-root hook
has not been reached yet.

Next: compare the new kernel's early bootstrap with `kernel-base-ci`, or get
UART output before GIC. The early-root source patch remains staged for the
next successful kernel.
## 2026-11-04: no-early control and the probe-stub fragility

- The `no-early` control kernel (no early-root patch, binary GIC, bring-up
  rets) reaches `bsd_init`: a single probe on the
  `_kernel_bootstrap_thread -> _bsd_init` call paints band 14.
- Probes inserted at call sites **inside** `bsd_init` (`kminit`,
  `IOKitBSDInit`, `loopattach`, `net_init_run`, `inittodr`, `IOFindBSDRoot`,
  `kebab_ufs_rootdev`) stop the boot around the GIC bands. A single probe at
  the `bsd_init` call site works, so the fragility is specific to the
  bsd_init body, not the probe helper itself.
- The framebuffer text logger also stays silent on the new kernel even with
  the GIC stub scratch hand-over, so text logs are not available.
- `10063-kebab-bsd-markers.patch` now paints hardcoded-framebuffer bands
  10-13 directly from `bsd_init` (start, after `kauth_init`, after
  `proc_ro_alloc`, after `setconf`) instead of using probe stubs. The CI
  build for that is run `41861722320`.
- Branches: `no-early` (control, no early-root), `no-srcgic` (binary-GIC
  variant with the source-GIC patch removed). Main keeps the source-GIC and
  early-root patches.


## 2026-11-08: early boot bisection

The framebuffer bands at the top of the screen are painted by DarwinBoot, not
by the kernel. A kernel-entry marker was added in `start_first_cpu` (MMU off,
physical `boot_args`, paint magenta at the top of the frame buffer) to prove
that the kernel entry really runs. With that marker and the entry-probe stage
bars, the cold-boot path was bisected with PSCI `SYSTEM_RESET` at successive
points:

- kernel entry, stage 1 and stage 2 (before the MMU is enabled): reached
- MMU enabled: reached (stage 3 reset fired)
- `arm_init` entry: reached
- `PE_init_platform` returned: reached
- `SecureDTInit` returned: reached
- `pe_identify_machine` returned: reached
- just before `pe_init_debug`: reached
- `PE_init_cpu` returned: not reached

`PE_init_cpu` is `pe_init_fiq()` in this tree (`pexpert/arm/hwtrace/hwtrace.c`).
Skipping `pe_init_fiq()` for KEBAB and adding a hard-coded GIC fallback for a
missing `/arm-io/gic` node did not change the visible result; the device still
ends in the Qualcomm 900E crash-dump port rather than a panic screen.

The earlier claims that the framebuffer `bsd_init` markers proved `bsd_init`
or `IOFindBSDRoot` are withdrawn: those bands are DarwinBoot colours. The
source markers and the panic screen are not reliable on this path yet.

Next: get a trustworthy signal out of `PE_init_cpu` / `pe_init_fiq` (reset
reliability is itself doubtful after early boot) or a crash PC from the 900E
crash dump. UFS and `IOFindBSDRoot` are still downstream of this blocker.


## 2026-11-09: QEMU entry fixture and the boot_args limitation

The QEMU raw-entry fixture (`scripts/probe-stock-entry.py` plus the
`qemu-entry` ADT) reproduces the 4 KiB kernel entry without a device. With
the QEMU monitor (`info registers` and `x/16gx`) the following was observed:

- `_start` and `start_first_cpu` are reached with MMU off and SP=0.
- `_arm_init` is reached with `SP=0xfffffff007ba8000`, which is exactly
  `_intstack_top`; the stack pointer itself is valid.
- The `boot_args` KVA the kernel receives (`0xfffffff01417c000` in the
  fixture) reads as all zero through the QEMU monitor. The fixture places
  its boot arguments at `0x5ff00000`, outside the kernel's bootstrap
  window, so this is a fixture limitation, not proof of a kernel bug.
- A clean 4 KiB kernel still faults at `0xfffffff007b933b8` in
  `__BOOTDATA`; a kernel with the SP-print probe faults earlier because the
  probe writes the KVA stack before the MMU is on. That probe was removed
  from the diagnosis.
- The QEMU `gdb-stop.py` register packet is not reliable on this kernel
  (`SCTLR_EL1` and `x1` both read `0x3454593d`); the QEMU monitor is the
  trustworthy source.

The framework was synced to `95ad781`, which adds the concurrent UFS path
documentation, RamBlock/AdrenoMetal pins and documentation cleanups. Those
storage changes are downstream of the early-kernel blocker and are not used
yet.

Next: use the full QEMU device build (B) once the Linux toolchain is
installed, or fix the raw fixture's boot_args window. The device is not
flashed for these tests.

## 2026-11-22: 4 KiB early boot - three page-table bugs and the stage bars

The 4 KiB kernel stopped between the kernel entry and `arm_init`. Bistecting
with PSCI resets had blamed `PE_init_cpu`; that conclusion was wrong. The
following defects were found in `osfmk/arm64/start.s` and fixed:

1. `create_l1_table_entry` and `create_l2_block_entries` had an extra
   `lsl #(TTE_SHIFT)` on the `add` that forms the entry pointer, on top of the
   `lsl #(TTE_SHIFT)` that already converts the index to a byte offset. Every
   entry was written eight table slots too far, so the bootstrap tables were
   mostly empty.
2. The `adrp lr, EXT(arm_init)` sequence had lost its `add x22 / sub x23`.
   `adrp` is PC-relative, so with the MMU off it yields the *physical* address;
   without the conversion the `ret` jumped at a physical address instead of the
   kernel KVA.
3. `TCR_EL1.T1SZ` was forced to 16. The 4 KiB geometry selects
   `T1SZ_BOOT`/`T0SZ_BOOT` = 26 (38-bit VA, L1 index bits 37:30); 16 made the
   hardware walk an L0 table that the bootstrap code never builds.

`10063-kebab-sp-print.patch` was also a hard blocker: the QEMU probe stores to
the **KVA** stack while the MMU is still off, i.e. to physical `0xffff...`, and
the CPU takes a data abort. The patch is now disabled (`*.patch.disabled`) and
the code was removed. The 11-09 note "the SP-print probe faults earlier" had
identified this, but the probe had been re-applied to the series.

### Observation method

Colour names were unreliable (the panel scanout is BGRA; alpha-0 colours are
ambiguous), so the markers are now **stage bars**: `KEBAB_STAGE n` clears the
screen to black and paints `n` white bars at the top. Counting bars is
independent of the channel order. Current ladder:

    1  _start                     7  TCR written
    2  start_first_cpu            8  TTBR0/TTBR1/MAIR written
    3  boot_args copied           9  VBAR written
    4  bootstrap pool invalidated 10 SCTLR written (MMU on)
    5  V=P + KVA mappings built   11 about to return to arm_init
    6  TTEs visible (dsb)         12 arm_init entered (paints itself)

`arm_init` paints 12 bars from C.

### The framebuffer is outside the boot_args window

`0x9C000000` is not covered by the TTBR0 identity mapping built from
`boot_args.memSize`, so **every marker store after the MMU is enabled faulted
in `start_first_cpu`**. The kernel was being killed by the debug marker, not by
the MMU. Two consequences:

- the "MMU-on blue marker" reports from earlier sessions were the store
  faulting, never the kernel reaching `arm_init`;
- the `arm_init` C marker would kill a real boot the same way.

A debug-only device identity mapping for the framebuffer (2 MiB blocks, ATTRINDX
1, plus an L2 table allocated from the bootstrap pool when the 1 GiB region is
not covered by the kernel window) was added to `start_first_cpu`. With it the
post-MMU bars are visible and the MMU transition was proven to work: enabling
the MMU, executing `mrs`, disabling it again and painting 10 bars succeeds.

### Current blocker

With the MMU on and the identity mapping working, the `ret` to the `arm_init`
KVA still does not execute (11 bars, no 12). The TTBR1 L1/L2 entries for that
KVA were reported missing by an MMU-on check and are now re-checked with the MU
off; `start_first_cpu` paints a persistent band at row 2000 when the entries are
missing. Next steps:

1. If the band appears: the KVA bootstrap mapping did not create the entry the
   return address needs. Print/encode `x22`, `x23`, `x30` and the KVA L1 index
   to find out which of them is not what `DarwinBoot` documents (entry pa
   `0x80004000`, window 3 GiB).
2. If it does not appear: the table is right and the problem is the walk -
   read `TTBR1_EL1` and `TCR_EL1` back after writing them and encode them in
   bars.
3. Only then look at `arm_init` itself; `PE_init_cpu`/`fiq_context_init` are
   still commented out on this path.

Update (late 11-22): three independent, MMU-off checks - the live x3 L1
pointer right after the KVA create_bootstrap_mapping call, TTBR1_EL1 later,
and the same after pinning x22 to VM_KERNEL_LINK_ADDRESS / x23 to the real
load address - all report that the KVA L1 entry for the rm_init address is
missing. So the boot_args bases are not the cause; the store either lands in a
different table or is overwritten. The image 
oBootLog39 encodes the three
checks as 1/2/3 bands at the bottom of the panel. Next: run this same kernel in
the QEMU full-device build and inspect ootstrap_pagetables in the monitor, or
instrument the L1 store itself.

Update (late 11-22, second pass): the KVA mapping problem was worked around by
building the KVA L1 entry and the 64 MiB kernel-image block mapping by hand in
start_first_cpu (the create_bootstrap_mapping call did not leave the entry
TTBR1 needed). With that, rm_init is reached for the first time (12 bars) and
the boot now runs through processor_bootstrap into rm_vm_init.

Current stop (image 
oBootLog45, bars painted by kebab_bars()): 31 bars,
then black and the Qualcomm 900E port. The ladder is 12 = rm_init entry,
13..18 = sign/slide/cpu_data_init/PE_init_platform(FALSE)/Apple timer
config/platform_stall, 19..25 = ml_parse_cpu_topology .. rm_vm_init,
26..31 = rm_vm_init sub-steps (26 entry, 27 before oot_tte, 28 after the
bootstrap-pool sanity check, 29 after vail_start, 30 after init_ptpages,
31 after the getsegdatafromheader block), 32 = before pmap_bootstrap,
33 = after it, 34 = function end.

So the crash is between the mach-o segment parsing and pmap_bootstrap. The
first thing in that window is kernel_mach_header_is_in_fileset() and the
PE_get_kc_header() assertions (ssert(segPLKTEXTEXECB &&
!segSizePLKTEXTEXEC) etc.); with the synthesized prelink those are the most
likely panic, followed by rm_vm_expand_kernel_el0_mappings().

Next: put a bar right after the fileset block, and try a build that skips the
fileset branch (kernel_mach_header_is_in_fileset() forced false) to see
whether the assertions are the stop.

Update (11-23): the TTBR1 switch was split into two probes. With the bootstrap
tables, `set_mmu_ttb_alternate(cpu_ttep)` succeeds (39 bars) - so the kernel
pmap built by `init_ptpages` does map the running code - but the first marker
after `set_mmu_ttb(invalid_ttep)` faults. The reason is that the framebuffer
(`0x9C000000`) is outside `boot_args.memSize`, so neither the static kernel
mapping nor the physmap covers it: with TTBR0 invalidated there is no VA for
the panel any more, and every post-switch marker store is a data abort. A
kernel with no post-switch markers (image `noBootLog49`) still stops at 39 bars,
so the marker was not the only problem, but it hides everything after the
switch.

Attempts to give the kernel pmap its own framebuffer mapping regressed to 38
bars (image `noBootLog52`): the 16 MiB device block installer placed just
before `set_mmu_ttb_alternate` faults while it runs. It needs a branch-by-branch
probe (L1 entry empty / table / block, `alloc_ptpage` result) before it can be
trusted. Note `arm_vm_map()` is only compiled under
`__ARM_KERNEL_PROTECT__ || XNU_MONITOR`, which is why the block installer
writes the L1/L2 entries by hand.

Process note: a failed kernel build still lets `buildimg.sh` package the stale
`kernel.macho`; check the build log's `== kernel: ... sha256` line before
flashing.

Next: (1) probe the FB block installer branch by branch, (2) once post-switch
markers work, walk `pmap_bootstrap` and the rest of `arm_init`, (3) remember
`PE_init_cpu`/`fiq_context_init` are still commented out.

Update (11-24): QEMU virt is now usable for this kernel. `make-kebab-adt.py`
takes `KEBAB_ADT_DRAM_BASE` and `UNIXNU_QEMU_ACCEL=tcg` (timebase 62.5 MHz), so
a kebab payload can be staged into the QEMU profile's ESP with `run-qemu.py`
(1 GiB) and a 512 MiB window. Two things came out of it:

1. The QEMU 4K reference kernel (same XNU source) reaches
   `Failed to mount root device @IOKitBSDInit.cpp:904`; its panic screen shows
   `TCR=0x22a51a251a`, `SCTLR=0x3454593d`, i.e. exactly the values the kebab
   kernel writes. The generic 4 KiB path is therefore sound.
2. DarwinBoot reports the kernel's virtual base as the **lowest segment**
   (`__PRELINK_TEXT`, `0xFFFFFFF00427C000`), not the mach header's link address
   (`0xfffffff007004000`). XNU corrects that itself in
   `Lkernelcache_base_found` (`x18 = mh_pa - BA_PHYS_BASE`), but `start.s`
   computed `arm_init`'s return KVA *before* that correction, so `lr` was
   shifted by the segment offset. The hand-written KVA mapping added on 11-22
   made that shifted address executable, which "worked" but left the kernel
   running 0x2D88000 above its link addresses: every absolute reference (mach-o
   header, segment table) points at the wrong KVA, which is why `arm_vm_init`
   died after `arm_init` started.

Fix applied: compute `lr` after the base correction and drop the hand-written
KVA mapping (`noBootLog54`). Device result: 11 bars plus the single band at row
2080, i.e. the TTBR1 table still has no L1 entry for `x22`, even though the KVA
`create_bootstrap_mapping` call runs. Next: dump `x18`, `x22`, `x23` and the
TTBR1 entry index on the device (bars or a persistent band pattern) to find out
whether `x18` is zero there (then `x22` is the `__PRELINK_TEXT` base and the
bootloader's pair needs fixing), and compare `TTBR1_EL1` against the `x3` table
pointer used by the mapping.

Update (11-25): the reason `arm_init` was never entered is now known.  The
`KEBAB_STAGE` macro loads its band stride into **x14**, and one of those
markers (stage 15) sat between the V=P and KVA `create_bootstrap_mapping`
calls.  x14 is the KVA virtual cursor, so the KVA mapping computed its L1
index from 0x87000 instead of the kernel base and wrote the entry at index 0.
`arm_init`'s entry was therefore never mapped, no matter what `lr`/`x19` said;
the QEMU page-table dump showed exactly that (`L1[0] = table`, everything
else empty).  Removing the marker fixed it (`noBootLog60`).

With that one change the kernel now runs through `arm_init`, `arm_vm_init`,
`init_ptpages`, `arm_vm_prot_init`, `arm_vm_physmap_init` and the TTBR switch:
the bars reach mark 40, the first marker painted after `kva_active` (the
`phystokv()` + cache flush path works, so the frame buffer is reachable through
the kernel pmap after all).  It stops before mark 41 (`pmap_bootstrap`); marks
44/45/46/47 bisect the window between `kva_active` and `sane_size`.

Markers now read `boot_args` + 0x28 (`Video.v_baseAddr`, 64-bit aligned) and
become silent when that value is not a 32-bit physical address, so the same
kernel can boot in QEMU where no frame buffer base is handed over.

Update (11-26): QEMU's boot_args explain the platform split.  On QEMU virt the
arguments are

    virtBase = 0xFFFFFFF00427C000   (__PRELINK_TEXT, not the mach header)
    physBase = 0x4807C000           (the mach header's own PA)
    memSize  = 0x20000000

so `x18 = _mh_execute_header - BA_PHYS_BASE` is zero, the base correction in
`Lkernelcache_base_found` does nothing and `x22` keeps the wrong value.  On the
device DarwinBoot places the image so that `x18` is non-zero, the correction
runs, and `x22` becomes `0xfffffff007004000`.  That is why the same kernel
clears the MMU enable on the device and faults on the first translated fetch in
QEMU.

The fix to try next: stop trusting `boot_args.virtBase` in `start.s`.  Set
`x22 = 0xfffffff007004000` (the mach header's link address, known at build
time) and `x23 = x0` (the mach header's runtime PA).  Every segment is placed
relative to that header, so one consistent pair is enough for both platforms.

Update (11-26b): `start.s` now derives the base pair from the mach header
instead of trusting `boot_args`: `x22 = VM_KERNEL_LINK_ADDRESS` (the header's
link address, a build-time constant) and `x23 = x0` (its runtime physical
address).  The slide is still subtracted from `x24` so the bootstrap mapping
starts at the header.  QEMU moved past the fetch that used to fault
(`0x4b217844` -> `0x4b217858`), so the constant is right, but it still dies on
a translated fetch later in the bootstrap.

On the device the ladder still stops at the TTBR0 invalidation
(`set_mmu_ttb(invalid_ttep)`), which is now bisected by compact marks placed
around it: 41 after the invalid TTBR0, 42 after `flush_mmu_tlb()`, 43 after
`kva_active = TRUE`.  `kebab_kva_on` is set before the switch so those markers
paint through `phystokv()` on TTBR1 while TTBR0 is already invalid.

Note for the next session: QEMU zeroes RAM when the guest resets, so a page
table dumped after the crash is meaningless; only the first `-d int` exception
tells the truth.

Update (11-26c): the marker blackout after the TTBR switch is explained.  The
panel's physical address is below `gPhysBase` on this board (the DarwinBoot
window starts above the framebuffer), and `phystokv()` panics for any PA
outside `[gPhysBase, gPhysBase + real_phys_size)`.  Every post-switch marker
called `phystokv(kebab_fb_pa)` and therefore panicked right after the switch -
which also explains why the earlier hand-written framebuffer mappings and the
`phystokv`-based painters never showed anything.

For bring-up the kernel now keeps the bootstrap V=P map in TTBR0
(`set_mmu_ttb(invalid_ttep)` is commented out) and leaves `kebab_kva_on`
FALSE, so the markers keep painting through their physical address.  Restore
`set_mmu_ttb(invalid_ttep & TTBR_BADDR_MASK)` and the KVA path once the kernel
boots past this point; a real fix maps the framebuffer into the kernel pmap
(e.g. in `arm_vm_physmap_init` or via the video console later).

Photo analysis note: counting stripes from a hand-held photo needs the actual
pitch (56 px for `kebab_bars`, 16 px for `kebab_bars_compact`); the code bars
(`kebab_code`, four full-width bars at rows 2250/2290/2330/2370) are the
unambiguous channel.

Update (11-27): the kernel changes are now one reproducible patch.  Until today
the port lived only in the cached work tree
(`out/.../tree/.cache/xnu-work`), so a fresh build produced a kernel without any
of the bring-up fixes.  `patches/xnu/10063-kebab-bringup.patch` now carries the
whole delta (39 files: the arch patches, the earlier `10063-kebab-*.patch`
series and every later fix, plus the new files `bsd/dev/kebab_ufs.c`,
`bsd/kern/source_pthread_bootstrap.c`, `config/MASTER.arm64.kebab` and
`pexpert/pexpert/arm64/KEBAB.h`), and `patches/xnu/series` selects only it.

The series must not list the individual patches any more: the combined patch
already contains their hunks (the XnuPrelink security-init and sparse-index
patches both touch this tree), and applying both fails with
"patch does not apply".

The framework checkout was also moved forward: `origin/main` is 633 commits
ahead of the `old-fw` branch this port started from, and it reads this device
repository through the same `board.toml`.  The worktree at
`/home/moemo/unixnu/UniXNU-main` builds the kebab kernel with the combined
patch; the old checkout stays at `old-fw` as the known-good fallback.

Update (11-27b): the upstream framework builds this kernel, but its firmware
path does not boot on kebab yet.  A kernel built by
`/home/moemo/unixnu/UniXNU-main` (upstream `origin/main`, 633 commits newer
than the `old-fw` branch) links and prelinks fine, and packaging that kernel
with the old framework produces a working boot image (`noBootLog83`).  The same
kernel packaged entirely by the new framework boots to a black screen or the
menu (`noBootLog82`), so the difference is in the new firmware volume or boot
image writer, not in XNU.

Two local fixes were needed for the new framework:

* `scripts/kebab_stubs.c` defines `arm64_platform_sleep_hook` as a null data
  symbol.  Newer ArmCpu revisions declare it `weak_import` and assign to it,
  which the kebab link cannot leave undefined.
* the new `scripts/unixnu/bootimg.py` does not pass `--dtb` to mkbootimg for
  header v2, so a v2 board (kebab) fails with "DTB image must not be empty".
  The header-v2 dtb argument from the old framework was ported over; the image
  then packs, but the result still does not boot.

Until the firmware path is understood, the working recipe is: build the kernel
with either checkout, then pack the image with the old framework
(`tmp/buildimg.sh`, which takes `KERNEL=`).

Update (11-27c): QEMU is not the faster channel it looked like.  With the
current kernel it faults on a *prefetch* at the physical address 0x4b217858
right after the MMU is enabled, i.e. the CPU runs with the MMU on but branches
to a physical address (TTBR0 then reports a translation fault).  That is a
different failure from the device, which boots past the switch, so QEMU cannot
stand in for the device yet.

For the device the marker channel was rebuilt again: `kebab_digit()` paints the
mark number as large seven-segment digits (40x90 px each, at row 2200), so a
photo or a spoken description gives the exact mark instead of a stripe count.
Marks 41-49 and the `arm_init` tail codes 10-14 use it.

Update (11-27d): the seven-segment number never appeared (`noBootLog84`), so
the mark right after the TTBR0 step (`kebab_digit(41)`) still does not run.
Since `set_mmu_ttb(invalid_ttep)` is commented out for bring-up, TTBR0 keeps
the bootstrap identity map and the markers write through their physical
address; a marker that does not appear therefore means execution stops before
it, not that the panel is unreachable.

Next session: place a digit mark immediately after `kebab_bars(39)` (before any
of the switch calls) to prove the renderer works, then move it forward one
call at a time.

Update (11-28): the work-tree edits are not persistent by themselves.  Every
build re-clones `.cache/xnu-work` from the feed and replays
`patches/xnu/series`, so anything edited directly in the tree is gone by the
next build.  That is why the seven-segment markers never appeared in
`noBootLog84`: the digit code existed only in the tree, the build re-created
the tree from the patch, and the kernel came out without it.

The workflow is therefore: edit the work tree, re-export
`patches/xnu/10063-kebab-bringup.patch`
(`git add -N` the new files, `git diff > patch`, `git reset`), and only then
build.  The patch now carries the digit renderer and the `kebab_digit()`
marks, and `kebab_digit(99)` is painted at the entry of `arm_init` as a proof
that the renderer reaches the panel.

Update (11-28b): the kernel now finishes `arm_init`.  With the seven-segment
markers in the patch (`noBootLog86`) the panel shows **14**, which is the mark
placed after `kernel_startup_initialize_upto(STARTUP_SUB_KPRINTF)`:

    10 arm_vm_init() returned
    11 sleep_token_buffer_init()
    12 PE_consistent_debug_inherit()
    13 serial_init()
    14 kernel_startup_initialize_upto(STARTUP_SUB_KPRINTF)

So the pmap, the TTBR switch (with TTBR0 kept warm for bring-up), the serial
probe and the kprintf initialisation all complete.  `noBootLog87` adds marks
15-20 (`PE_create_console`, `PE_init_printf`, `cpu_machine_idle_init`,
`PE_init_platform`, `ml_map_cpu_pio`, `cpu_timebase_init`) and it still stops
at 14, so the next suspect is `kprintf()` itself or `PE_create_console()`;
`noBootLog88` splits that with 21 (right after the kprintf) and 22 (right
before `PE_create_console`).

Workflow reminder: the patch must be re-exported after every work-tree edit
(`tmp/export-patch.sh`), otherwise the next build silently drops it.

Update (11-28c): the stop at mark 22 is `PE_create_console()`, not kprintf.
The first thing that function does is `check_for_panic_log()`, which reads the
head of the frame buffer through `PE_state.video.v_baseAddr` - a value
`boot_args` supplies as a **physical** address.  Once the kernel pmap is live
that address is not mapped as a VA, so the read faults.

The fix keeps the kernel's own convention: map the frame buffer with
`ml_io_map()` (the early-boot `io_map` path that grabs a kernel VA from
`virtual_space_start` and maps it with block descriptors) and replace
`PE_state.video.v_baseAddr` with the returned VA before `PE_create_console()`.
Marks 23/24 bracket the mapping so the next photo shows whether the map itself
succeeds (`noBootLog89`).

Update (11-28d): `check_for_panic_log()` was the real blocker at mark 22/23.
`pexpert/pexpert/arm64/KEBAB.h` inherited two defines from the BCM2837 header
this port started from:

    #define PLATFORM_PANIC_LOG_PADDR  0x3c0fc000
    #define PLATFORM_PANIC_LOG_SIZE   16384

0x3c0fc000 is a Raspberry Pi address.  With the define present the function
takes the `ml_io_map_wcomb(PLATFORM_PANIC_LOG_PADDR, ...)` path, maps that
(nonexistent) physical range, reads it and bzeroes it - a fault on kebab.  The
defines are removed so the function uses the device tree's `/pram` node and
returns early when it is absent (build 93).

Also note the framebuffer convention: `initialize_screen()` only treats
`PE_state.video.v_baseAddr` as a physical address when bit0 is set (the iBoot
marker); with bit0 clear it is used as a kernel virtual address.  The kernel now
sets bit0 so XNU maps the buffer itself with `ml_io_map_unmappable()` and the
correct cache attributes.

Update (11-28e): the video console is up.  With the panic-log address removed
from `KEBAB.h` and from the device tree (`noBootLog94`) the panel shows **20**,
which means

    23 the framebuffer was handed over as a physical address (bit0 set)
    15 PE_create_console()          -> video console created
    16 PE_init_printf()             -> kprintf output enabled
    17 cpu_machine_idle_init()
    18 PE_init_platform(TRUE, ...)
    19 ml_map_cpu_pio()
    20 cpu_timebase_init()

`check_for_panic_log()` was the blocker: the old framework injected `/pram`
with a default base of 0x17F00000 for every board, and the kernel mapped and
zeroed that range before the console existed.  The injection now only happens
when the board configures `[adt] pram`, and `KEBAB.h` no longer defines
`PLATFORM_PANIC_LOG_PADDR` (0x3c0fc000 came from the BCM2837 header).

Marks 27/28 now bracket the `dram-base` / `dram-size` lookups and the stack
guard setup right before `machine_startup()` (`noBootLog95`).

Update (11-28f): the kernel is now well inside `kernel_bootstrap`.  The panel
shows the mark number as a seven-segment figure (40x90 px, bottom of the
screen), which removed all the stripe-counting guesswork.  Marks reached:

    25 check_for_panic_log()          33 console_init()
    26 PE_initialize_console()        34 stackshot_init()
    27 dram-base / dram-size lookups  35 sched_init()
    28 stack guard, before machine_   36 mac_policy_init()
       startup()                     37 startup_initialize_upto(MACH_IPC)
    29 machine_conf()                 38 PMAP_ACTIVATE_KERNEL
    30 kernel_bootstrap() entry
    31 vm_mem_bootstrap()
    32 startup_initialize_upto(OSLOG)

So the scheduler, MAC policy and Mach IPC are initialised and the kernel pmap
is active.  Notes for the next session:

* The kernel's own console text does not appear on the panel even though the
  video console was created (mark 15) and `PE_init_printf` ran (mark 16); the
  digits prove the frame buffer still takes writes.  Next experiment: force
  `disableConsoleOutput = FALSE` and make sure `switch_to_serial_console()` was
  not selected by `serial_init()`.
* `kebab_bars()` still clears 8 MB per call; keep it for the early ladder only
  and use `kebab_digit()` after the console exists.

Update (11-28g, end of session): `kernel_bootstrap` runs to its last statement.
`noBootLog99` shows **49**:

    45 restartable_init()      48 exception_init()
    46 workq_init()            49 kernel_thread_create()
    47 turnstiles_init()       50 (after load_context - never reached by design)

So the Mach subsystems, the exception handler and the bootstrap thread are all
in place; `load_context(thread)` then switches to `kernel_bootstrap_thread`.
Whether that switch and the IOKit bring-up inside the thread work is the next
question, and the answer needs marks inside `kernel_bootstrap_thread`.

Next session:

1. Put `kebab_digit()` marks at the top of `kernel_bootstrap_thread` and around
   `PE_init_iokit`, `IOKitInitialize`, `machine_lockdown` and the driver match
   loop.
2. The kernel console still prints nothing to the panel; force
   `disableConsoleOutput = FALSE` and make sure the serial console was not
   selected, so panics become readable instead of a frozen digit.
3. Keep the habit: edit the work tree, run `tmp/export-patch.sh`, then build.

Update (11-29): `kernel_bootstrap_thread` runs into the BSD stage.   Marks

    51 thread entry            59 vm_commpage_text_init()
    52 idle_thread_create()    60 mac_policy_initmach()
    53 sched_startup()         61 OSKextRemoveKextBootstrap()
    54 STARTUP_SUB_THREAD_CALL  62 machine_lockdown()
    55 mapping_adjust()        63 PE_lockdown_iokit()
    56 STARTUP_SUB_SYSCTL
    57 PE_init_iokit()          -> the platform expert comes up
    58 initialize_screen(kPEAcquireScreen)

and the panel stops at **63**: `kperf_init_early()` hangs, because its first
statement is `ml_wait_max_cpus()`, which never returns while only the boot CPU
is online (the secondary CPUs are not started on this bring-up).  kperf is
optional, so the call is skipped for now (build 102); mark 64 now sits right
after where it was.

Still open: the kernel's own console text never reaches the panel even after
`initialize_screen(kPEAcquireScreen)`, although the frame buffer takes the
digit writes.  Worth checking next: `console_is_serial()` /
`switch_to_serial_console()` (serial_init() may have claimed the console) and
the video console's `vc_initialize` path.

Update (11-29b): `kperf_init_early()` was a hang, not a crash - it starts with
`ml_wait_max_cpus()`, which never returns while only the boot CPU is online.
It is skipped now, and the next blocker turned out to be deliberate:
`bsd_init()` began with

    kebab_bsd_mark(16);
    panic("KEBAB PANIC TEST");

a leftover probe from the earlier bring-up.  It is removed (build 103), so the
kernel now enters the BSD side for real.

The BSD side had its own marker channel, `kebab_bsd_mark()`, which paints
coloured bands through `kebab_fb_va` / `kebab_fb_band`.  Those globals are
filled by the GIC stub and are zero here, so every BSD mark was dead.  They now
call `kebab_digit()` instead (70 at bsd_init entry, 71 after `throttle_init`,
72 after `dev_kmem_init`, 73 after `kauth_init`, 74 after the kernel proc is
set up, 75 in the later root-mount path), which shows exactly how far the BSD
initialisation gets.

Update (11-29c): the BSD half of `bsd_init` is mapped with three-digit marks.
Progress and the blockers found, in order:

    70 bsd_init entry            84 bsd_bufferinit()
    71 throttle_init()           85 IOKitInitializeTime()
    72 dev_kmem_init()           86 vfsinit()
    73 kauth_init()              88 mbinit()
    74 kernel proc set up        89 audit_init()
    76 process_name()            90 knote_init()
    77 fdt_init()                91 aio_init()
    78 mac_policy_initbsd()      92 (after pthread_init)
    80 check_policy_init()       94 psem_cache_init()
    81 proc_list_unlock()        97 (after the networking block)
    82 proc_set_task()          102 memorystatus_init()
    83 proc_update_creds_onproc()

Blockers:

* `pthread_init()` faults inside the libpthread kernel init (lock groups,
  pthread hash, `thread_call_allocate`, sysctl oid).  Skipped for now; the
  networking init (`nwk_wq_init`, `dlil_init`, `socketinit`, `domaininit`,
  `skywalk_init`, `necp_init`, `netagent_init`) depends on it and is skipped
  as well until pthreads work.
* `sysctl_mib_init()` calls `ml_wait_max_cpus()` and hangs forever because the
  secondary CPUs never come online on this bring-up - the same root cause as
  the earlier `kperf_init_early()` hang.

Warning from build 114: unblocking `ml_wait_max_cpus()` *globally* (calling
`ml_set_max_cpus()` right after `ml_parse_cpu_topology()`) is wrong.  It lets
SMP-dependent initialisers run before the secondary CPUs exist, the SoC
hard-faults, and the phone drops into EDL/900E.  The fix is now local:
`sysctl_mib_init()` uses `machine_info.max_cpus` without waiting, and the
global unlock is gone.

Build 115 also adds a console probe right after
`initialize_screen(NULL, kPEAcquireScreen)`:

    kprintf("KEBAB CONSOLE PROBE via kprintf\n");
    vcputc_options('K', true);

If the K appears but the kprintf text does not, the console ring buffer or
`disableConsoleOutput` is at fault; if neither appears, `vcputc_options` is not
reaching the frame buffer.  Knowing this makes the remaining panics readable
instead of a blind digit chase.

Update (11-29d): the missing kernel text is explained.  `vcputc_options()`
only draws when `gc_initialized && gc_enabled`, and `initialize_screen()`
computes

    graphics_now = gc_graphics_boot && !gc_desire_text;
    gc_enable(!graphics_now);

`PE_create_console()` picks `kPEGraphicsMode` whenever
`PE_state.video.v_display` is set, and that sets `gc_graphics_boot = TRUE`.  So
`graphics_now` is TRUE, `gc_enable(FALSE)` runs, and every character is dropped
- Apple draws the boot logo in that mode, not text.  The frame buffer still
takes direct writes, which is why the digit markers always worked.

Build 118 clears `PE_state.video.v_display` right before `PE_create_console()`,
so the console takes `kPETextMode`, `gc_graphics_boot` stays FALSE and the video
console draws the kernel log as text.  This should turn every future panic into
a readable message instead of a frozen digit.

Update (11-29e, session end): the console is readable and the kernel reaches
IOKit platform matching.

What the panel showed (noBootLog121, a photo):

    panic: Unable to find driver for this platform: "ARMSTD"
    @IOPlatformExpert.cpp:2292
    Debugger called

so IOKit's matching ran to completion and fell through to `IOPanicPlatform` -
no platform expert driver claims this machine.  The name "ARMSTD" appears in
neither the kernel binary nor the ADT, so it is produced at run time; finding
who produces it is the first task next time.

Fixed along the way:

* The video console never drew text because `PE_create_console()` selected
  `kPEGraphicsMode` (v_display was set), which sets `gc_graphics_boot` and makes
  `initialize_screen()` call `gc_enable(FALSE)`.  Clearing
  `PE_state.video.v_display` before the call switches it to `kPETextMode` and
  the kernel log appears on the panel (build 118).  `v_scale` only scales the
  Apple-logo progress art, never the font, so 2x did nothing for text.
* `kebab_log_dump()` mirrors console output into a 14x45 ring and repaints it
  with the XNU `iso_font` at 3x on a black panel; it runs from `panic()` and is
  what made the message above readable (build 121).  Note: the big text draws
  mirrored, so the glyph bit order in `kebab_bigtext_at()` still needs to be
  flipped.
* Calling that dump from every `kebab_digit()` (build 123) covered the small
  console text without drawing anything useful, so it was reverted.
* `sysctl_mib_init()` used `ml_wait_max_cpus()`, which never returns while only
  the boot CPU is online; it now uses `real_ncpus` (build 118), and the boot
  moved from mark 102 to 103.
* `IOPanicPlatform::start()` now reports the missing driver and returns true
  instead of panicking (build 122), so the next blocker becomes visible.

Next session:

1. Find where the platform nub name comes from (run-time, not in the binaries).
2. Decide the platform expert strategy: a minimal in-tree `IOPlatformExpert`
   subclass for this board, or making the ADT match Apple's AppleARMPlatform.
3. The big-text dump should be triggered deliberately (a marker call or a panic)
   and its glyph order fixed, so it stops covering the small console text.

Update (11-30): BSD autoconfiguration starts.

`noBootLog128` shows **108**, so `bsd_autoconf()` is entered (107), `kminit()`
returns (108) and the boot stops in the `pseudo_inits` loop that follows, before
`IOKitBSDInit()`:

    bsd_autoconf()  -> 107 entered
    kminit()        -> 108 returned
    pseudo_inits[]  -> 109 never reached
    IOKitBSDInit()  -> 110/111
    setconf/IOFindBSDRoot -> 112/113

The platform-expert gap is *not* blocking any more: build 122 turned
`IOPanicPlatform::start()` from a panic into a report plus `return true`, and the
boot now runs well past IOKit matching.

The big-text log is still empty (`LOGEMPTY`) even though
`kebab_log_putc()` is compiled into `video_console.o` and is called from
`vcputc_options()`:

    strings .../osfmk/DEVELOPMENT/video_console.o | grep kebab
    kebab_log_putc

so the characters that reach the panel do not come through any of
`console_write_char()`, `console_write_unbuffered()` or `vcputc_options()`.
Next time: instrument `kebab_log_putc()` itself (write a counter into the frame
buffer directly) to prove whether it is ever entered, and if not, find the real
output path - the visible small text is produced by something else.

Also fixed today: the glyph order in `kebab_bigtext_at()` (iso_font is LSB-first,
which is why the 121 dump read mirrored), and the console height experiment
(v_height = 1200) was reverted because it broke the display.

Update (11-30b, stopped mid-build): the printf capture is wired but not yet
built.  `vprintf_internal()` in `osfmk/kern/printf.c` now mirrors the formatted
line into the kebab log ring:

    __doprnt(fmt, ap, console_printbuf_putc, &info_data, 16, TRUE);
    kebab_log_puts(info_data.str);
    kebab_log_putc('\n');

That is the path that actually produces the text visible on the panel, which is
why hooking `console_write_char`, `console_write_unbuffered` and
`vcputc_options` all left the ring empty (`LOGEMPTY`).  The build was stopped on
request before it finished, so the next session should build and flash it
(nothing else changed since `noBootLog128`).

Context from https://unixnu.com/porting/log-capture: the documented evidence
paths are firmware Advanced Logger + QR export before handoff, then UART or
framebuffer capture for XNU, then a persistent log region in storage with a
Linux or recovery reader.  kebab has no UART, so framebuffer capture is the
only handoff channel; the persistent reader would reuse `bsd/dev/kebab_ufs.c`
once the root device works.  The device repo already carries an older binary
framebuffer logger (`scripts/kebab-fb-log.c`, hooks `printf`/`vprintf`); its
approach is what the source-level capture above adopts.

Update (12-01): the on-panel log works and bsd_init moves again.

The log pipeline was fine - the `LOGEMPTY` marker was a false alarm because
`kebab_log_seen++` never made it into `kebab_log_putc()` (the edit's pattern did
not match the `'\r'` line).  With the counter fixed (`noBootLog130`) the
bottom-eight-line dump shows real text, and the photograph of `noBootLog131`
reads:

    using 15418 buffer headers and 9757 cluster IO buffer headers
    IOService: not registry member at registerService
    OSKext::register_subsystem_strings: ...
    mbinit: done [64 MB total pool size, (64/0)]

Captured through: `vprintf_internal()` mirrors the formatted line into the
ring, and a first-call probe confirms characters arrive.  So the console chain
that matters is `printf -> vprintf_internal` (the earlier hooks on
`console_write_char`, `console_write_unbuffered` and `vcputc_options` were on
paths this boot does not use).

Progress with the pseudo-device table (marks 120..133, order from the generated
`ioconf.c`):

    0 pty_init        5 random_init     10 sdt_init    (skipped)
    1 ptmx_init       6 dtrace_init   (skipped)  11 systrace_init
    2 mdevinit        7 helper_init     12 fbt_init   (skipped)
    3 bpf_init        8 lockstat_init   13 profile_init (skipped)
    4 fsevents_init   9 lockprof_init

`noBootLog131` stopped at **126** = `dtrace_init`.  The DTrace family
(`dtrace_init`, `sdt_init`, `fbt_init`, `profile_init`) is skipped now
(`noBootLog132`) and the boot advances to **127 = `helper_init`**, where it
stops.  `helper_init` is the next target.

Update (12-02): the pseudo-device loop completes and the DTrace fault is named.

`noBootLog133`/`134` photos read:

    KEBAB: pseudo[13] count=1 done
    KEBAB: IOKitBSDInit enter
    IOService: not registry member at registerService()
    KEBAB: IOKitBSDInit returned 0
    panic(cpu 0 caller 0xfffffff0073d320): Kernel data abort
          at pc 0xfffffff00745300c, lr 0xfffffff007453140

so `bsd_autoconf()` completes (marks 107..111), `IOKitBSDInit()` returns 0, and
the fault is the *next* call in `bsd_init`: `dtrace_postinit()`.  The PC/LR fall
inside `_dtrace_vcanload()` and `_dtrace_speculation_discard()` with `far: 0`,
i.e. a NULL dereference in the DTrace interpreter - expected, because
`dtrace_init()` itself is skipped (it hangs) and so the interpreter state it
needs was never created.

Build 135 skips `dtrace_postinit()` as well.  Its result is not yet known: the
panel showed no marker digit at the bottom, so the next session should look at
the screen again (the log dump may hold a new panic, or the console may not be
reaching the marker path).

Status of the DTrace family in this port: `dtrace_init`, `helper_init`,
`lockstat_init`, `lockprof_init`, `sdt_init`, `systrace_init`, `fbt_init`,
`profile_init` (pseudo indices 6..13) and now `dtrace_postinit()` are all
skipped.  Re-enabling them needs a working DTrace core, which in turn needs the
timer/interrupt plumbing that is still missing.

Update (12-03): bsd_autoconf completes and the fault after it is bracketed.

`noBootLog136` (photographed) reads

    KEBAB: IOKitBSDInit enter
    IOService: not registry member at registerService()
    KEBAB: IOKitBSDInit returned 0
    KEBAB: bsd_autoconf returned
    panic(cpu 0 caller 0xfffffff0073d320): Kernel data abort
          at pc 0xfffffff00745304c, lr 0xfffffff007453140

So `bsd_autoconf()` (marks 107..111) is complete and the data abort follows it.
`ether_family_init()` needed `dlil_init()` and is now disabled together with the
whole networking tail of `bsd_init` (cfil/pkt_mnglr/utun/ipsec/netsrc/nstat/
mptcp/rvi/if_redirect/kctl_test/net_init_run), all of which depend on the
`dlil`/`socket`/`domain` initialisers that this bring-up skips (build 138).

The faulting PC/LR still resolve into `_dtrace_vcanload` (0x7453044..0x7453158)
with `pc` at +8 and `lr` inside the same function, and the prelinked kernel's
`__TEXT vmaddr` is 0xfffffff007004000, so the symbol mapping is valid: the abort
really happens inside DTrace code even though `dtrace_postinit()` is skipped.
That is the open question for the next session.

To answer it without guessing, build 139 prints one line per statement after
`bsd_autoconf`:

    KEBAB: mark105 (post dtrace_postinit)
    KEBAB: mark106 (post ether_family_init)
    KEBAB: mark114 (post networking block)
    KEBAB: inittodr enter / returned
    KEBAB: setconf enter / returned

The last line before the abort names the statement.  A photograph of
`noBootLog139` is pending.

Update (12-03b, from the `noBootLog139` photograph): the abort sits between two
traces.  The panel reads

    KEBAB: IOKitBSDInit returned 0
    KEBAB: bsd_autoconf returned
    KEBAB: mark105 (post dtrace_postinit)
    panic(cpu 0 caller 0xfffffff0073d320): Kernel data abort at pc ...

`mark106` never prints, and the only code executed between those two traces is

    { kebab_digit(106); }

because `bsd_init_kprintf()` is an empty macro at `DEBUG_BSDINIT 0` and
`ether_family_init()` is commented out.  So the next experiment is to replace
every marker in that tail with a printf-only trace (no frame buffer write):
`kebab_digit()` itself is then the suspect, most likely because writing
0x9C000000 directly is no longer valid by this point in the boot (the identity
mapping established by the bootstrap tables may no longer cover the panel).

This also explains why the faulting PC kept looking like `_dtrace_vcanload`:
the data abort is reported for a store, and the recorded PC/LR did not match the
marker code we expected, so the address attribution needs to be revisited once
the digits are out of the way.

Update (12-04): BSD init reaches the root-device path and the UFS controller
answers.  With every networking/DTrace init skipped the trace tail of
`noBootLog141` reads

    KEBAB: mark104
    KEBAB: mark105
    KEBAB: mark105b (post loopattach/gif/pflog)
    KEBAB: mark106
    KEBAB: mark114
    KEBAB: inittodr enter / returned
    KEBAB: mark115
    KEBAB: setconf enter
    KEBAB: mark112

so `bsd_autoconf`, `inittodr` and `setconf` all run and `IOFindBSDRoot` is
entered.  The first blocker there was the device tree: the ADT carried no
`/kebab-ufs` node.

Root cause: schema v2 boards build the ADT with the framework's
`devicetree.generate()` from the board DTS, not with the device repo's
`make-kebab-adt.py`, so the node the latter creates never existed.  It is now
injected by `generate()` when the board sets `[adt] kebab_ufs_base` /
`kebab_ufs_size` (both added to board.toml), packed as two little-endian 64-bit
cells because `kebab_ufs.c` memcpy()s the property.  Verified: the payload ADT
now contains `kebab-ufs`.

With the node in place (`noBootLog142b`) the UFS host controller responds:

    KEBAB UFS: mapping 0x1d84000 size 0x30000
    KEBAB UFS: mapped at 0xfffffffbf55fc000
    KEBAB UFS: VER 0x300 CAP 0x1587031f HCE 0x1 HCS 0x1

`HCE`/`HCS` are both set, so ABL left the controller running.  The 1 MiB bounce
buffer made `kmem_alloc_contig()` the next suspect; it was reduced to 64 KiB and
the allocation now succeeds:

    KEBAB UFS: kmem_alloc_contig 81920 bytes align 0x3fff max_pnum 0x0
    KEBAB UFS: kmem_alloc_contig -> 0x0 dma 0xf1...

A data abort follows immediately, so the next step is inside the
`pmap_find_phys()`/contiguity-check block that runs after the allocation; build
144 adds a trace around each of those statements (built but not yet flashed when
the session stopped).

Update (12-05): the UFS DMA path is reached but touching the controller this way
hard-faults the SoC.

Progress on `noBootLog144` (photographed):

    KEBAB UFS: VER 0x300 CAP 0x1587031f HCE 0x1
    KEBAB UFS: kmem_alloc_contig 81920 bytes align 0x3fff max_pnum 0x0
    KEBAB UFS: kmem_alloc_contig -> 0x0 dma 0xf1...

then a data abort before the contiguity check.  `CAP_64AS` (bit 24) is set in
CAP, so the 32-bit DMA limit was not the problem: the alignment test failed
because this kernel runs 4 KiB pages, so `kmem_alloc_contig()` only guarantees a
16 KiB aligned *virtual* address while the physical address stays 4 KiB aligned.

Two changes followed:

* allocate `DMA_SIZE + 16 KiB` and slide the window up to the next 16 KiB
  physical boundary (build 145);
* drop the virtual-address part of the alignment check, since only the physical
  address reaches the controller (build 146).

Build 146 produced a black screen and the phone dropped into EDL/900E, i.e. a
hard fault rather than a kernel panic.  Likely causes, to investigate next:

1. the bootloader may leave the UFS SMMU/IOMMU enabled, so our physical DMA
   addresses are not what the controller sees;
2. the controller is already running (`HCE=1`, `HCS=1`) and is written to
   without halting it first.

The device needs a stock `boot_a` (or an MSM/QFIL flash) to come back.

Update (12-05b): three UFS takeover strategies, all of them end in EDL.

With `/kebab-ufs` in the ADT the host answers (`VER 0x300 CAP 0x1587031f
HCE 0x1 HCS 0x101`) and the DMA window is aligned (4 KiB pages mean the
physical run has to be slid to a 16 KiB boundary; only the physical address
matters).  Then:

1. **Program while running** (`noBootLog146`): writing UTRLRSR/UTRLBA on a
   running host dropped the SoC into EDL.
2. **Halt, program, restart** (`noBootLog153`): `HCE=0` works and `HCS` reads
   back 0, but `HCE=1` never comes back and the boot hangs there.
3. **Adopt the firmware's list** (`noBootLog154`): mapping the UTRLBA the
   firmware installed works (`adopt ready`), but ringing the doorbell with our
   UTRD hard-faults the SoC.  Clearing the UTRD CT bit (bit 24 - the reference
   driver writes `0x10000000 | DD`, this driver had `... | (1 << 24)`, which
   made the host parse the UCD as a task-management UPIU) did not change the
   result (`noBootLog155`).

Key facts gathered along the way:

* `bsd/vfs/vfs_subr.c`: `bdevvp()` panics when the bdevsw entry is missing; the
  four panics now return errors, so a missing root device prints
  `bdevvp: open failed ...` and `vfs_mountroot` returns, letting bsd_init retry
  instead of panicking.
* `vfs_mountroot` is reached (`KEBAB: vfs_mountroot enter rootdev 0x6000000`)
  and fails on the missing block device, as expected without a UFS root.
* On kona the UFS stream is *unmatched* in the apps-SMMU (the only valid SMR
  belongs to the display, 0x820/0x402), so its DMA is physical and the SMMU must
  not be touched - see the reference driver `drivers/Sm8250Ufs/NativeUfs.cpp` in
  github.com/ye3912/unixnu-oneplus-8-pro.  That repository (OnePlus 8 Pro,
  SM8250, same iPadOS 17.7.11 profile) is the working sibling port; its root is
  an APFS **Data ramdisk** matched by `root_match_volume_uuid`, and
  github.com/ye3912/apfs builds that seed from the public IPSW in Actions.

Because the first DMA faults even with a correct UTRD, driving this controller
needs the cold-start sequence (clocks, PHY tables, link startup, ICE) that the
reference driver implements in ~4800 lines.  The cheaper path to a running
system is the 8 Pro's ramdisk root.

Update (12-05c): the first UFS command still hard-faults, even with the DMA
window fixed.

Established along the way:

* `bdevvp()` no longer panics on a missing bdevsw entry; bsd_init now prints
  `root mount failed 3 times (errno 19), stopping here` and stays on that screen
  instead of scrolling or panicking.
* `kmem_alloc_contig()` with `max_pnum = atop(4 GiB)` finds no free run at this
  point: `vm_page_find_contiguous(max=24, low=1048576)` scans one page and
  yields nothing, so the low 4 GiB is effectively full (our window starts around
  2.5 GiB and the kernel, zones and boot buffers occupy it).
* Allocating anywhere puts the buffer at 0x20bd1c000 (8.4 GiB); submitting a
  command with that address hard-faults the SoC, and 8.4 GiB is above the range
  the reference port uses.
* The last attempt allocated a *16 KiB* command block (UTRL page, UCD page and
  an 8 KiB bounce buffer) below 4 GiB and pointed the UTRD/UCD/data at it.  The
  panel went black, i.e. the command still faults the bus.

So the remaining difference from the working port is not the UTRD format, the
command type bit or the address window.  The reference port for this exact
device is github.com/GFander/UniXNU-kebab - 8 cores, real UFS + APFS + encrypted
Data, SpringBoard, GPU - but it is a **16 KiB page** kernel with iOS 16.7.16
userland, built on its own Mu-Silicium tree and a `xnu-8796` patch series
(`patches/xnu-8796-kebab/0070-kebab-ufs-driver.patch` is the same takeover code
we have).  Continuing this 4 KiB / iPadOS 17.7.11 fork means reproducing their
whole hardware layer; the alternative is to adopt their base and adapt it.

Decision (12-05, end of session): continue on this 4 KiB / iPadOS 17.7.11
branch (option B) rather than adopting the sibling repository.

The remaining work is the hardware layer the working port already has, in this
order of value:

1. **UFS command DMA.** The controller answers, can be halted, and accepts an
   adopted list, yet the first command still hard-faults the bus.  The reference
   driver that works on this device is
   `patches/xnu-8796-kebab/0070-kebab-ufs-driver.patch` in
   github.com/GFander/UniXNU-kebab (16 KiB pages, own Mu-Silicium tree).  Compare
   the parts this fork does not have: UIC error acknowledgement, the ICE/session
   state around the data path, and the XPU/NoC view of the buffer's physical
   range.  Everything else (UTRD layout, CT bit, takeover order, list adoption,
   alignment) has been checked against it already.
2. **A low DRAM carveout.** The low 4 GiB has no free contiguous run at bsd_init
   (`vm_page_find_contiguous(max=24, low=1048576)` scans a single page), so the
   working low-memory command block could not be placed.  A reserved region
   described in the ADT (as the reference port does for its windows) would make
   the placement deterministic.
3. **Display and USB console.** The sibling port has a working CDC-ACM kernel
   console, which would replace photographs entirely; that needs the USB device
   controller side of this SoC.

Until (1) is solved the port stops in the root-mount loop, which is now graceful
and readable:
`KEBAB: root mount failed 3 times (errno 19), stopping here`.
`noBootLog158` is the last image that reaches that state safely; `noBootLog159`
(16 KiB low command block) black-screens and should not be reflashed.

Update (12-06): the UFS hard faults are explained by where the request list lives.

The four earlier failures (write while running, halt/restart, adopt the
firmware's list with our UTRD, high DMA with the corrected CT bit) now have one
cause.  Reading slot 0 of the list the firmware left behind
(`REG_UTRLBA`) returns

    slot0 dw0 0xafafafaf dw2 0xafafafaf ucd 0xafafafafafafafaf

i.e. XNU's freed-memory poison.  DarwinBoot's transfer-list buffer was freed and
reused by the kernel long before `bsd_init`, so:

* the controller's own UTRLBA points at memory that no longer holds a request
  list, and ringing that doorbell makes it fetch `0xafafafaf` as a UTRD - with
  the CT bit set (task management) and a poison UCD address, which is exactly a
  DMA to an unmapped address: external abort, SoC into EDL;
* replacing the list (`UTRLBA <- our buffer`) while the host runs leaves the
  controller with an inconsistent state;
* halting first works (`HCE=0`, `HCS` reads back 0) but restarting does not
  (`HCE=1` never sets `HCS.DP`), because halting also drops the link/PHY state
  the firmware had set up.

So the blocks are ordered, and none of them is the DMA address:

1. the firmware's list is unusable (freed), so the driver must own the list, and
2. the host cannot be restarted without re-initialising clocks and PHY.

That is exactly why the working port for this device carries a cold-start
driver (`drivers/Sm8250Ufs/NativeUfs.cpp` in github.com/ye3912/unixnu-oneplus-8-pro,
and the `xnu-8796` series in github.com/GFander/UniXNU-kebab): their comment says
the stock ShengUfs "assumes firmware brought the link up, which this boot chain
does not".

Next: implement the cold start for this board - power/GDSC, the UFS clock roots
in GCC, the PHY tables, link startup - then re-run the takeover and TUR.  The
probing aids stay in place: `noBootLog164` prints the slot-0 poison without
submitting anything and is safe to flash.

Update (12-06b): the takeover works; the first command does not, and the address
range is not the reason.

`noBootLog165` reached `KEBAB UFS: takeover done` - installing **both** list
bases is what the host needs:

    ufs_wr(REG_UTRLBA,  list_lo);   ufs_wr(REG_UTRLBAU,  list_hi);
    ufs_wr(REG_UTMRLBA, tm_lo);     ufs_wr(REG_UTMRLBAU, tm_hi);   /* 0x70/0x74 */
    ufs_wr(REG_UTRLRSR, 1);

The task-management base had never been programmed before, so the earlier
"program while running" attempt left the host without a valid UTMRBA.

`noBootLog166` added per-command tracing and shows the failure precisely:

    KEBAB UFS: takeover done
    KEBAB UFS: ring tag 0 cdb 00 len 0      <- UTRD built, doorbell about to ring
    (black, EDL)

So the first doorbell is what kills the SoC, and the following attempts ruled
out the address:

* high window (8.4 GiB, `noBootLog163`): fault;
* any-window with the DRAM clamp removed (`noBootLog168`): allocation failed,
  `vm_page_find_contiguous(max=10, low=1572864)` finds nothing below 6 GiB;
* 1 GiB owned window so that every byte of kernel memory is in [3 GiB, 4 GiB)
  (`noBootLog169`): still black.

`gDramBase` is 0xC0000000 and `/chosen` reports 3 GiB, but a 40 KiB allocation
at 8.4 GiB succeeded and zeroed without faulting, so the real DRAM is larger and
the `/chosen` numbers describe the payload window, not the memory the kernel
runs in.

Conclusion: the host cannot fetch a descriptor from memory this kernel
allocated, at any address it can reach.  The remaining explanations are the
access-control layers a cold start would program - XPU/permission for the UFS
master, or the ICE/session state of the data path - and both need the cold-start
sequence (clocks, PHY, link, ICE) that the working sibling port implements.

State left behind: `board.toml` is back to `owned_memory_size = "0xC0000000"`
(the configuration that boots), the driver keeps the takeover and command
tracing, `dram_end = 0` so the allocation is unconstrained again, and
`noBootLog169` should not be reflashed.

Update (12-06c): the USB console lands on the same wall as UFS.

The DWC3 CDC-ACM console from the sibling port is now in this tree
(`bsd/dev/kebab_usb.c`, registered in `bsd/conf/files`, started from
`bsd_init` behind `kebabusb=1`, and every `printf` line is mirrored into its log
ring from `osfcn/kern/printf.c`).  Two things were needed to build it: the file
must be staged by `export-patch.sh` (`git add -N`) or the work tree reset drops
it, and `kdp_serial_panic_reenter()` (from the reference KDP patch) has to be
neutralised.

Behaviour on the device:

* `noBootLog173`: `KEBAB: mark105` and `KEBAB: usb start` print, then nothing -
  no `usb start returned`, and the host never sees a CDC-ACM port;
* `noBootLog174` (which paints the log ring big and spins after the call):
  the dump never appears either, so `kebab_usb_start()` does not return.

`kebab_usb_start()` gated on the boot argument did print in 173, so the argument
arrives; the driver then blocks inside its own bring-up - the register accesses
to DWC3 (0x0a600000) or QSCRATCH (0x0a6f8800).

That is consistent with UFS: this boot chain does not hand the kernel a powered
and clocked peripheral.  The sibling port can restart DWC3 because its boot
chain leaves it "powered, clocked, in device mode and halted"; ours does not.

The shared dependency is now clear:

    GCC clock controller + GDSC power domains
        -> UFS cold start (host reset, PHY tables, link startup)
        -> DWC3 init (controller reset, event buffer, endpoints)

So the clock/power layer is the single piece that unlocks both peripherals, and
it is also what the reference drivers spend most of their code on
(`powerGdsc`, `enableBranch`, `forceRcgRoot` in Sm8250Ufs; the same helpers in
the 8 Pro port).

Booting stays usable: without `kebabusb=1` the kernel reaches the mount loop and
stops there with the summary painted.

Images: `noBootLog173`/`174` carry the USB code; `noBootLog168` is the last image
whose UFS path reaches `takeover done` and then faults on the first doorbell.

Update (12-06d): clock state measured, and un-gating the branches is not enough.

`noBootLog177` read the GCC block (offsets from `gcc-kona.c` via
`drivers/Sm8250Ufs/Sm8250Facts.h`):

    KEBAB GCC: gdsc 0xf822f000        bit31=1 -> UFS PHY power domain is ON
    KEBAB GCC: branch axi      0x00000221   bit0=1 enabled
    KEBAB GCC: branch ahb      0x00000001
    KEBAB GCC: branch unipro   0x00000221
    ... all nine branches enabled
    KEBAB GCC: root axi_rcg    0x80000000   bit31 -> ROOT OFF
    KEBAB GCC: root ice_rcg    0x80000000
    KEBAB GCC: root unipro_rcg 0x80000000
    KEBAB GCC: root phy_aux_rcg 0x80000000

So the power domain is on and the branches read enabled, but all four RCG roots
are stopped.

`noBootLog178` tried the full sequence (power, branches, then forcing each root
through the `clk_rcg2` handshake).  The kernel stops at the first root write
(`0x77024`) - no further output - so the RCG block cannot be touched from here.

`noBootLog179` then followed the reference `adoptStage` exactly: keep the four
DMA-relevant branches on by clearing the hardware gate bit (bit 1) and do not
touch the roots.  That is the fix the reference documents - "the descriptor
fetch can still wait on a gated clock and the doorbell then never completes" -
and this port reproduces the measurement:

    KEBAB GCC: keep axi       0x00000221 -> 0x00000201
    KEBAB GCC: keep aggre_axi 0x00000001 -> 0x00000001
    KEBAB GCC: keep unipro    0x00000221 -> 0x00000201
    KEBAB GCC: keep ice_core  0x00000221 -> 0x00000201
    KEBAB GCC: enable done
    KEBAB UFS: takeover done
    KEBAB UFS: ring tag 0 cdb 00 len 0
    (black, EDL)

The DMA buffer is real DRAM: `raw pa 0x206d20000` = 8.7 GiB, inside the
3..15 GiB the kernel actually owns, so the target address exists.  With power
on, the branches un-gated and both list bases installed, the first doorbell
still faults the bus.

What is left: the two access-control layers that a full cold start programs -

* the UFS ICE block at 0x01d90000 (is a keyslot enabled for the LUN, and does
  it constrain which memory the controller may touch?),
* the XPU/NoC permissions of the UFS master (which DRAM ranges it may read).

Both need register access to blocks this port has not mapped yet, and both are
what the reference driver inspects before it touches a request list.

Update (12-06e): ICE ruled out, RCG update handshake stalls, branch clocks do
report running.

`noBootLog180` dumped the UFS ICE block (0x01d90000, 32 words): every register
reads 0x00000000, so no keyslot is armed and inline crypto cannot be what
rejects the DMA.

The same build instrumented the root forcing.  Writing ROOT_EN stores and reads
back correctly:

    KEBAB GCC: root 0x77024 read 0x80000000
    KEBAB GCC: root 0x77024 wrote 0x80000002, now 0x80000002
    KEBAB GCC: root 0x77024 still-off (0x80000002)

`noBootLog181` added the full `clk_rcg2` handshake (CFG, ROOT_EN, UPDATE, wait
for UPDATE to clear, release ROOT_EN).  With CFG reading 0x00010103 the sequence
reaches

    KEBAB GCC: root 0x77024 cmd 0x80000000 cfg 0x00010103
    KEBAB GCC: root 0x77024 root_en cmd 0x80000002
    KEBAB GCC: root 0x77024 update cmd 0x80000003

and then the kernel stops: reading the RCG register after UPDATE is raised never
returns.  Root forcing is therefore not usable from this boot state, and the
same stall explains the silent stop in `noBootLog178`.

Useful correction: the branch registers read 0x00000221, i.e. bit 31 (CLK_OFF)
is clear, so the branches are not hardware-gated and are delivering whatever
their root produces.  Those roots read ROOT_OFF, but the reference port's adopt
path - the one that works - does not touch them either, and never reports a
stall there.

Where that leaves the port: power on, ICE off, both list bases installed, DMA in
real DRAM at 0x206d20000, branch clocks ungated, and the first doorbell still
faults the bus.  The one layer not yet inspected is the XPU/NoC permission of
the UFS master, which has no documented register map in the material at hand.

Images: `noBootLog179` (adopt path, ring then black), `noBootLog180` (ICE dump),
`noBootLog181` (RCG update, stalls).  Safe fallbacks: `noBootLog168` or any image
with `kebabgcc=0`.

Update (12-06f, end of session): the helper-thread ring produced no output.

`noBootLog183` builds the TUR in slot 0, starts a kernel thread whose only job
is `ufs_wr(REG_UTRLDBR, 1)`, and from the main thread waits 20 ms and then dumps
the apps-SMMU state (SCR0, SGFSR, SGFSYNR0/1, S2CR0) at 0x15000000 - the same
diagnostic the reference driver calls its "level 13".  On the device not even
`KEBAB RING: helper started` appears, so the SoC is gone before or during the
first print, i.e. the stall is not a wedged helper thread but the interconnect
itself.

State at the end of 12-06:

* power domain on (`gdsc 0xf822f000`), nine branches enabled, branch CLK_OFF
  clear, ICE block entirely zero (no keyslot), both list bases installed,
  `takeover done` reached, DMA inside real DRAM (`0x206d20000`), and the first
  doorbell still faults the bus;
* root forcing is not available: setting UPDATE never returns when the RCG
  register is read back (`noBootLog181`);
* USB CDC-ACM builds and starts but its bring-up blocks (no clock/power from this
  boot chain) - `noBootLog173` shows `KEBAB: usb start` and nothing after it.

Next avenues, in order of expected value:

1. Get the boot chain to hand over a powered, clocked UFS block the way the
   sibling port's does - that is a DarwinBoot/payload change, not a kernel one.
2. Read the XPU/BCM permission registers for the UFS master; no register map is
   available in the material at hand, so this needs the vendor kernel source.
3. Move the port onto the working sibling repository (16 KiB pages, iOS 16.7.16),
   where UFS, display and touch already work on this exact device.

Recovery: the device falls into EDL after each ring attempt; hold power for 15 s,
boot to FASTBOOT with vol-up + vol-down + power, then
`fastboot flash boot_a <stock boot image>` or an MSM/QFIL restore.

Update (12-07): the first doorbell takes the whole interconnect down, not just a
helper thread.

The ring probe (`kebabring=1`) builds the TUR in slot 0, starts a kernel thread
whose only action is the doorbell store, waits 20 ms in the main thread and then
reads the apps-SMMU.  Results:

* `noBootLog184`: `KEBAB RING: helper started, waiting` is the last line.  The
  probe then printed `done`/DBR/IS - i.e. it read the UFS block - and that read
  is what killed the main thread.
* `noBootLog185` removed every UFS access after the ring and reads only the SMMU
  (0x15000000, a different bridge): still black, EDL.

So the rejection is not local to the controller: the doorbell makes the UFS
master issue a fetch that the NoC/XPU refuses, and the failing access wedges the
bus the whole SoC shares.

Also confirmed from the firmware side: `docs/patches/mu-silicium-kebab.patch`
disables `QcomPkg/Drivers/UFSDxe` ("vendor driver hangs/asserts"), so the only
component that ever brought UFS up is **ABL**.  ABL keeps its own descriptors and
its own XPU windows; nothing in our chain re-programs them for the memory XNU
owns, and XNU's window starts at 0xC0000000 (3 GiB) while the controller's
DMA is happily used by ABL below that.

Consequences for the port:

* the kernel cannot make this controller DMA into its own memory, at any address
  it can allocate (measured: 8.4 and 8.7 GiB, and a 1 GiB owned window at
  3-4 GiB - all fault);
* root forcing, ICE and SMMU inspection are all dead ends from XNU's side;
* what is missing is firmware-side ownership of UFS (clocks, PHY, ICE and the
  XPU resource group for the UFS master), which the working kebab port does in
  its own Mu-Silicium tree.

Options, in order of likelihood of success:

1. Bring UFS up in our firmware (UEFI/DarwinBoot) the way the reference does,
   instead of relying on ABL's leftovers.
2. Adopt the working sibling repository for this device (16 KiB pages, iOS
   16.7.16, UFS + display + touch already validated).
3. Keep this 4 KiB / iPadOS branch as a kernel-side research vehicle and accept
   that storage is blocked until (1) happens.

Recovery after each ring test: hold power 15 s, vol-up + vol-down + power for
FASTBOOT, then flash a stock `boot_a` or restore with MSM/QFIL.

Update (12-07b): firmware takeover tried, kernel cold start tried, both stop on
the same clock root.

**Firmware.** `UFSDxe` was re-enabled in
`Platforms/OnePlus/kebabPkg/Include/DXE.inc` (it had been disabled as
"hangs/asserts") and the firmware rebuilt: the image grows by 24 KiB and the boot
gets past DXE without an assert, but the kernel still faults on the first
doorbell, so the vendor driver is failing quietly ("EnableUfsIOC = 1" and
"UfsSmmuConfigForOtherBootDev = 1" are already set in the kebab configuration
map).  No block device appears.

**Kernel cold start.** `kebab_ufs_cold_start()` now implements the reference
sequence with the PHY tables generated directly from
`drivers/Sm8250Ufs/Sm8250Facts.h` (76 rate-A writes, 45 second-lane writes), and
runs behind `kebabcold=1`:

1. GDSC power on, nine branch clocks ungated -> both print and read back;
2. BCR pulse (GCC 0x77000): **stalls the SoC** (`noBootLog188`), so it is now
   opt-in via `kebabbcr=1`;
3. with the pulse skipped (`noBootLog189`) the sequence reaches
   `KEBAB COLD: phy calibrate`, then stalls on the first PHY register write.

That last stall is consistent with the measurement in `noBootLog177`: the PHY
aux root (`0x770a0`) reads ROOT_OFF, so the PHY block has no clock and every
access to 0x01d87000 wedges the bus.  The roots cannot be started from here
either - raising UPDATE never returns (`noBootLog181`).

So every route to the controller (adopt ABL's host, halt and reprogram, adopt
its list, cold start, firmware driver) ends at the same place: the UFS/PHY clock
roots are stopped and this kernel cannot start them.

What that leaves:

* the clock roots are presumably started by firmware that survived on other
  boards - the reference port's Mu-Silicium tree is not published, and the
  vendor `UFSDxe` in ours fails quietly;
* the vendor kernel clock driver (`gcc-kona.c`) votes for these roots through
  the RPMh/RPM resource layer, which this port has no driver for.  Bringing up
  RPMh (or writing the roots by a path that does not stall) is the next real
  piece of work.

Images: `noBootLog186`/`187` (firmware with UFSDxe), `noBootLog188` (BCR stall),
`noBootLog189` (PHY stall).  Safe fallbacks: `noBootLog168`, or any image built
with `kebabcold=0`.

Update (12-07c): the firmware log now reaches the kernel, and it shows that the
vendor UFS driver never runs.

The `KebabFwLog` ring from the working port is integrated into this Mu-Silicium
tree:

* `Silicon/Silicium/SiliciumPkg/Include/KebabFwLog.h`
* `Drivers/KebabFwLogDxe` (reserves 0xF44C0000, 64 pages, magic 'KFLG')
* registered in `kebab.dsc` `[Components]` and `kebab.fdf` `[FV.FvMain]` before
  `Include/DXE.inc`
* `FrameBufferSerialPortLib.c` appends every rendered byte (the static
  `KebabFwLogAppend` above)
* the region is declared `Reserv` in `kebabPkg/Library/MemoryMapLib` as
  "Kebab FwLog" - without that descriptor the DXE allocator clashes with the
  range and the boot stops at "MMU Init"

The kernel reads it back behind `kebabfwlog=1` (head of the ring plus a keyword
sweep; `noBootLog192` printed only the tail, which is all `NOTIFY` lines).

`noBootLog193` shows the firmware transcript:

    FWK| [KFLG] reserved F44C0000 size 3FFF0, log starts here
    FWH| Loading driver at ... SecurityStubDxe.efi
    FWH| Loading driver at ... QcomPkgDxe.efi
    FWH| PlatformPeiUpdateCallbackType7: Failed to get OCR speeds! Status = Aborted
    FWH| [KebabRamDisk] entry, payload at 9FF00000
    FWH| [KebabRamDisk] MBR: start 2048 sectors, 131072 size 0x6057440
    FWH| [KebabRamDisk] block device installed: Success
    FWH| Loading driver at ... SetupBrowser.efi
    FWH| Error: Image at 0x0008B7B4C000 start failed: 00000000000001
    FWK| Error: Image at 0x0008B7B4C000 start failed: 00000000000001

Two facts follow:

1. **No UFSDxe message appears at all** - not even its own banner.  The single
   "start failed" line is the driver failing in its entry point, so the vendor
   stack never configures clocks, PHY, ICE or the SMMU window.  Disabling it and
   re-enabling it changes nothing else: ABL remains the only component that ever
   brought UFS up.
2. Our payload ramdisk path works (`KebabRamDisk` installs a block device and a
   FAT filesystem), so the firmware's own storage plumbing is fine.

That closes the firmware avenue as well: the vendor driver cannot initialise UFS
on this board, and this kernel cannot start the stopped clock roots.

Where the port stands:

* kernel: reaches the mount loop, gracefully reports the missing root device;
  UFS writes wedge the NoC on the first doorbell;
* firmware: boots, keeps a readable log, installs a ramdisk, but UFS is only ever
  initialised by ABL, whose XPU/clock state XNU cannot reuse;
* observability is now good: `kebabfwlog=1` exports the DXE transcript.

Remaining honest options: adopt the working sibling repository (validated UFS,
display, touch on this device), or write a firmware UFS bring-up from the vendor
kernel's clock/PHY program - the latter is what the reference port's own
Mu-Silicium tree does, and it is not published.

Update (12-07d, end of session): firmware log infrastructure works; the RPMh
interface dump is not captured yet.

What is in place and verified:

* `KebabFwLog` ring (0xF44C0000, 64 pages, 'KFLG') is built into our firmware,
  the framebuffer serial library appends every rendered byte, the region is
  reserved in `MemoryMapLib`, and `kebabfwlog=1` exports it to the panel from
  XNU (`noBootLog192`/`193`).
* The reference `KebabRpmhProbeDxe` is integrated too: `noBootLog194` logs
  `KRP: probe armed: t5 in 5 s, eod on EndOfDxe`, so the probe runs and its
  DEBUG output reaches the ring.
* The firmware transcript shows the vendor `UFSDxe` failing in its entry point
  (`Error: Image at ... start failed: 00000000000001`) with no message of its
  own, and our payload ramdisk installing cleanly
  (`[KebabRamDisk] block device installed: Success`).

The missing piece for the RPMh work is the probe's own dump: it fires on a 5 s
timer and again at EndOfDxe, which is later than XNU's first read of the ring.
`kebabfwlog` now reads the ring a second time from the mount-failure path and
paints it big, but that path is only reached when UFS is skipped
(`kebabskipufs=1`), and the last two attempts did not reach it - one because
`kebabcold=1` was still armed (the cold start stalls at the PHY), the next with
the argument removed because the adopt path rings the doorbell and wedges the
bus.  `noBootLog199` (`kebabskipufs=1`, no cold start) was expected to reach it;
the panel reading was inconclusive.

Next session, in order:

1. Confirm `noBootLog199` reaches `KEBAB UFS: skipped by kebabskipufs` and then
   the big-text firmware-log view; if not, check that the argument reaches the
   kernel (`strings` the payload, or print it in `kebab_ufs_init`).
2. Read the `KRP: t5 ... iface=0x...` dump from that view.  `RpmhDxe` ships as a
   vendor binary in the FV (`CB29F4D1-...RpmhDxe`), so the interface has to be
   called through the pointer the probe reports, not through a header.
3. With the interface known, vote the UFS clock resources on from firmware (the
   vendor kernel's clock driver does this through RPMh), then let XNU adopt a
   host whose roots are running - the state the working sibling port boots in.

Update (12-07e): SMMU and GPLL0 measured; the RCG roots are the only anomaly
left.

Read-only inventory from `noBootLog200` (apps-SMMU 0x15000000) and
`noBootLog201` (GCC 0x000..0x040):

    KEBAB SMMU: idr0 0x490817e7 idr1 0x00000014  sgfsr 0x00000000
    KEBAB SMMU: sid 0x0e0 smr 0x00000000 s2cr 0x00000000 (valid 0)
    KEBAB SMMU: sid 0x4e0 smr 0x00000000 s2cr 0x00000000 (valid 0)
    KEBAB SMMU: sid 0x080 smr 0x84002661 s2cr 0x80000039 (valid 1 type 1)
    KEBAB SMMU: sid 0x060 smr 0x00000000 s2cr 0x802000ff (valid 0)

    KEBAB GCC: gdsc 0xf822f000
    KEBAB GCC: pll0[0x000] 0x01000034
    KEBAB GCC: pll0[0x010] 0x00000005      (bit0 = lock detected)
    KEBAB GCC: pll0[0x018] 0x00485699
    KEBAB GCC: pll0[0x01c] 0x00002261

Interpretation:

* the two SIDs the upstream DTS gives the UFS node (0x0e0, 0x4e0) are **not
  programmed** in the live SMMU, so the host is an unmatched stream: its DMA is
  physical, and a fault there would be recorded - `sgfsr` is 0.  The SMMU is not
  the reason the doorbell wedges the bus.
* GPLL0 reports lock (status bit 0), so the PLL that feeds the AXI/ICE/UniPro
  roots is running.

With power (GDSC PWR_ON), nine ungated branches, a locked GPLL0, no ICE keyslot
and no SMMU match, the only remaining anomaly is that the four UFS RCG roots
stay in ROOT_OFF and the RCG `UPDATE` handshake never returns (the register read
after UPDATE hangs the bus).  That is exactly the layer the task book flags as
second priority: parent clocks / RPMh votes, and the RCG programming sequence
itself.

Next experiments, cheapest first:

1. Read the CFG of each root and decode SRC_SEL/SRC_DIV against the parent map of
   `gcc-sm8250.c`, then set a known-good parent (BI_TCXO for phy_aux, GPLL0 main
   for axi/ice/unipro) *before* raising UPDATE.
2. Only raise UPDATE after that, and use a single read with a pre-armed timer
   rather than a polling loop, so a stalled read is distinguishable from a
   timeout.
3. If UPDATE still stalls, treat the RCG block as unusable from XNU and move the
   clock programming into firmware, where the vendor UEFI/RPMh path exists.

Update (12-08): **the UFS clock roots are running.** Firmware-side clock
programming works where the kernel's does not.

`KebabUfsClockDxe` (new DXE driver in the Mu-Silicium tree) runs the same
sequence XNU cannot: GDSC power, nine branch clocks, then for each of the four
RCG roots `CFG.SRC_SEL`, `CMD.ROOT_EN`, `CMD.UPDATE` - and deliberately **no
read-back after UPDATE**, because that read is what wedges the bus from XNU.

`noBootLog203` logs:

    FWH| Loading driver ... KebabUfsClockDxe.efi
    FWH| [KUFSCLK] gdsc before f822f000 / after f822f000
    FWH| [KUFSCLK] branch 77010 221 -> 221 ... (all nine)
    FWH| [KUFSCLK] rcg 77024 before cmd 0 cfg 100103
    FWH| [KUFSCLK] rcg 77024 cfg <- 100103 (sel 1)
    FWH| [KUFSCLK] rcg 7706c before cmd 0 cfg 103
    FWH| [KUFSCLK] rcg 77084 before cmd 0 cfg 100103
    FWH| [KUFSCLK] rcg 770a0 before cmd 0 cfg 0
    FWH| [KUFSCLK] done, no read-back after UPDATE

and then, from XNU:

    KEBAB GCC: root axi_rcg 0x00000002

0x00000002 is ROOT_EN set with ROOT_OFF clear: **the AXI root is running**, where
every earlier image read 0x80000000.  Two things follow:

1. the RCG block is reachable and programmable - just not from XNU, where any
   UPDATE is followed by an unreadable register;
2. in UEFI the roots already read `cmd 0` (not ROOT_OFF), so something between
   DXE and XNU (ExitBootServices or DarwinBoot) leaves them stopped; the driver
   now starts them again at DXE time and they survive into the kernel.

`noBootLog205` re-enabled the UFS commands against that state: the takeover
still succeeds and the first doorbell still wedges the SoC.  So the clock root
was necessary but not sufficient - what remains is the data path itself
(NoC/BCM vote for the UFS master, or XPU), which is the next layer the task book
lists.

Until that is solved the safe images are the ones with `kebabskipufs=1`
(`noBootLog204`), which reaches the mount loop and shows the firmware log.

Update (12-08b): RPMh is reachable from firmware, but only as a binary interface.

`KebabRpmhDumpDxe` (firmware) locates the RPMh protocol and halts so one
photograph carries the answer.  Note: `ConOut` does not exist while DXE drivers
dispatch, so the dump goes through `DEBUG()` (which reaches the framebuffer
serial port and the KFLG ring); printing with `gST->ConOut` produced nothing.

Result on the device:

    [KRPM] locate
    [KRPM] status   0x0000000000000000
    [KRPM] iface    0x00000000b2f9b0d8
    ...

so the protocol is present and `LocateProtocol` succeeds.  There is however **no
header for it anywhere in the tree** (`grep -r e1d0b573` finds only this port's
own files): the vendor `RpmhDxe` ships as a binary inside the FV, and the GUID
itself had to be taken from the reference probe, which derived it from the
binary.  Calling the interface therefore needs the vtable layout to be
reconstructed from the image - the next real piece of work if the NoC/BCM vote
turns out to be what blocks the UFS data path.

Session state:

* UFS clock roots are started by firmware and survive into XNU (`root axi_rcg`
  reads 0x00000002), the first real breakthrough after days of work;
* the first doorbell still wedges the interconnect, so the remaining layer is the
  data path: NoC/BCM bandwidth vote for the UFS master, or XPU permissions;
* safe image: `noBootLog204` (`kebabskipufs=1`) reaches the mount loop;
* diagnostic images: `noBootLog203`/`206`/`207` (firmware clock driver and RPMh
  dump) - 207 halts in DXE on purpose.

Update (12-09): the RPMh protocol interface is mapped out.

`KebabRpmhDumpDxe` (prints through DEBUG, then halts) produced:

    [KRPM] status    0x0000000000000000
    [KRPM] iface     0x00000000b2f9b0d8
    [KRPM] word      0x00000000b2f9a001   <- word[0], low bit set
    [KRPM] word      0x00000000b2f8d5a4
    [KRPM] word      0x00000000b2f8d5bc
    [KRPM] word      0x00000000b2f8d5f8
    [KRPM] word      0x00000000b2f8d634
    [KRPM] word      0x00000000b2f8d678
    [KRPM] word      0x00000000b2f8d6bc
    [KRPM] word      0x00000000b2f8d700
    [KRPM] halted, photograph this screen

`RpmhDxe` therefore loads at 0xb2f80000 and publishes a table whose entries sit
at RVAs 0xd5a4, 0xd5bc, 0xd5f8, 0xd634, 0xd678, 0xd6bc and 0xd700 - inside the
binary's `.text` (mapped at VA 0x1000, size 0xd000, so RVA 0xd5a4 is valid).
Disassembling those wrappers is the next step for any NoC/BCM vote.
For completeness, a scan of the PE's `.data` also finds a 24-entry pointer array
at `.data+0x0e0`, which is presumably the driver's own internal dispatch table.

Also measured in the same boot (all from the firmware transcript):

    [KUFSCLK] gdsc before/after f822f000
    [KUFSCLK] branch 77010 221 -> 221  (and the other eight)
    [KUFSCLK] rcg 77024 before cmd 0 cfg 100103 / cfg <- 100103 (sel 1)
    [KUFSCLK] rcg 7706c before cmd 0 cfg 103 / cfg <- 103 (sel 1)
    [KUFSCLK] rcg 77084 before cmd 0 cfg 100103 / cfg <- 100103 (sel 1)
    [KUFSCLK] rcg 770a0 before cmd 0 cfg 0 / cfg <- 0 (sel 0)
    [KUFSCLK] done, no read-back after UPDATE

A reserved low-memory DMA window for UFS was also added and validated:
`{"Kebab UFS DMA", 0x93000000, 0x10000}` in `MemoryMapLib` (the first attempt at
0x90000000 overlapped `PIL Reserved`, which spans 0x8BF00000..0x92400000 and
the firmware refused to boot with a clear message).  `kebablowdma=1` makes the
kernel use that window instead of `kmem_alloc_contig`, so a DMA placed below the
kernel window can finally be tested with the clock roots running.

Update (12-10): firmware clock roots plus a firmware-reserved DMA window - the
first abort is now the kernel's own bookkeeping, not the bus.

Build chain that made it this far:

* `noBootLog203`: `KebabUfsClockDxe` starts the four UFS RCG roots at DXE; XNU
  then reads `root axi_rcg 0x00000002` (ROOT_EN set, ROOT_OFF clear).
* `noBootLog207`/`208`: `KebabRpmhDumpDxe` printed the RPMh protocol interface
  (`status 0`, `iface 0xb2f9b0d8`, seven table words) and halted on purpose; it
  had to be removed again because the halt stops the boot before XNU
  (`noBootLog209` looked "stuck in UEFI" for that reason).
* `{"Kebab UFS DMA", 0x93000000, 0x10000}` in `MemoryMapLib` reserves a low
  window; the first attempt at 0x90000000 overlapped `PIL Reserved`
  (0x8BF00000..0x92400000) and the firmware refused to boot, which was a clean
  diagnostic.
* `kebablowdma=1` makes the driver use that window instead of
  `kmem_alloc_contig`.

Three kernel-side faults surfaced in sequence, all inside `kebab_ufs_init`
(symbolised from the panic PC/LR) and all caused by treating firmware DRAM as if
it were a kernel allocation:

1. `noBootLog210`: data abort in the contiguity check - `pmap_find_phys` knows
   nothing about the reserved window.  Fixed by skipping the walk when
   `su.firmware_dma` is set.
2. `noBootLog211`: data abort right after the skip - `dma_sync()` runs
   `dc civac` on a mapping that `ml_io_map` created as device memory, which
   faults.  Fixed by returning early from `dma_sync` for the reserved window
   (it is uncached, so no maintenance is needed).
3. `noBootLog212`: still a data abort at pc 0xfffffff007475ef0,
   lr 0xfffffff007475a98 - both inside `kebab_ufs_init`, i.e. the next thing the
   takeover does with that window.  This is where the session stopped.

State: the low-DMA path gets further than anything before (no EDL, no bus wedge -
the SoC survives and reports a normal kernel data abort), and the remaining issue
is the driver's own handling of a device-mapped DMA window.  Next step is to stop
using `ml_io_map` for it: reserve the window in the ADT and let XNU map it as
normal cached memory, or keep the window but move the descriptor access behind a
uncached-safe accessor.

Update (12-11): the takeover now runs end to end on the firmware-reserved DMA
window; the first doorbell still wedges the SoC.

`kebab_ufs_init` was rewritten because every failure since 12-10 traced back to
the same structural mistake: the low-DMA path had been inserted with a `goto`
that skipped the host mapping, so `su.regs` stayed NULL and the first register
read faulted at address 0.  The function is now laid out as: probes -> skip
bail-out -> ADT lookup and host mapping -> VER/CAP check -> DMA window choice ->
alignment check -> optional contiguity walk -> takeover.

Two device-mapped-memory bugs surfaced while getting there, both real:

* `bzero()` on the `ml_io_map` window can emit `dc zva`, which faults on device
  memory - replaced by `kebab_dma_zero()`, an explicit volatile word loop for the
  firmware window;
* `dma_sync()`'s `dc civac` has the same problem - it returns early when
  `su.firmware_dma` is set (the mapping is uncached, so nothing is needed).

`noBootLog213` then shows the complete takeover:

    KEBAB UFS: mapping 0x1d84000 size 0x30000 / mapped at 0xfffffff700000000
    KEBAB UFS: VER 0x300 CAP 0x1587031f HCE 0x1 HCS 0x101
    KEBAB UFS: low DMA at 0x93000000 (firmware reserved)
    KEBAB UFS: firmware DMA window, skipping the pmap walk
    KEBAB UFS: DMA PA 0x93000000 size 0x6000
    KEBAB UFS: lists stopped RSR 0x0 TRSR 0x0
    KEBAB UFS: install UTRLBA 0x93000000 UTMRBA 0x93003000
    KEBAB UFS: readback UTRLBA 0x93000000 UTMRBA 0x93003000
    KEBAB UFS: start lists
    KEBAB UFS: takeover done

and `noBootLog214` gets past the command setup to `ring tag 0`, after which the
SoC drops into EDL again.

So with the clock roots running, both list bases installed and read back, the
DMA window inside firmware-reserved DRAM below the kernel window, no ICE keyslot
and no SMMU translation, the first doorbell still takes the interconnect down.
Every layer this port can check by itself now passes; what remains is the
access-control layer for the UFS master (XPU/NoC), which has no documented
register map in the material at hand - the same conclusion the task book reached
as its seventh priority.

Safe images: `noBootLog204` (kebabskipufs=1).  Diagnostic: `noBootLog213`.

Update (12-11b): SMMU bypass for the UFS streams changes nothing.

`kebabsmmu=1` programmes the two UFS stream entries as `S2CR.TYPE = 0b10`
(bypass) and makes `SMR` match the SID, leaving the display's entry at 0x080
alone, then reports SCR0, both S2CR/SMR pairs and SGFSR before the takeover.
`noBootLog215` still drops into EDL after `ring tag 0`.

The exclusion list is now complete for everything this port can reach:

    clock roots      started by firmware, read back as 0x00000002 in XNU
    GDSC             PWR_ON
    branch clocks    nine enabled, CLK_OFF clear
    ICE              all registers zero, no keyslot
    apps-SMMU        UFS SIDs unmatched; explicit bypass changes nothing
    DMA window       firmware-reserved 0x93000000 below the kernel window
    request lists    UTRLBA/UTMRBA installed and read back identically
    host             takeover and list start both succeed

Only the UFS master's access-control layer (XPU/NoC) is left, and no register
map for it exists in the material at hand (`grep -ri xpu` over the vendor
binaries and the reference drivers yields nothing beyond the note that a fault
there is indistinguishable from an SMMU fault without the global fault status -
which we read, and it is 0).

What would move this forward:

1. a kona XPU/BCM register map, or the vendor kernel's `xpu`/`bcm` driver, to
   grant the UFS master the DRAM range XNU owns;
2. or the working sibling repository, where this layer is already solved.

Images: `noBootLog213` (full takeover, panics in the command path before the
dc-zva fix), `noBootLog214` (reaches `ring tag 0`, then EDL), `noBootLog215`
(SMMU bypass, same outcome).  Safe: `noBootLog204`.

Update (12-11c): the host reports a fatal error before the first doorbell - the
v2 task book's HCS decode was the right lead.

Two real bugs fixed from that review:

1. `UTMRLRSR` was left at 0.  The takeover stops both lists and only restarted
   `UTRLRSR`, so `HCS.UTMRLRDY` could never set; both are now restarted.
2. the readiness check now decodes HCS bit by bit and gives up (without ringing)
   if the lists are not ready.

`noBootLog217` (with `kebabnoring=1`, so the doorbell is not written at all):

    KEBAB UFS: takeover HCE 0x1 HCS 0x11f IS 0x400 RSR 0x1 TRSR 0x0 DBR 0x0 TDBR 0x0
    KEBAB UFS: lists stopped RSR 0x0 TRSR 0x0
    KEBAB UFS: install UTRLBA 0x93000000 UTMRBA 0x93003000
    KEBAB UFS: readback UTRLBA 0x93000000 UTMRBA 0x93003000
    KEBAB UFS: start lists
    KEBAB UFS: HCS 0x0000011f dp 1 utrlrdy 1 utmrrdy 1 uicrdy 1 err 0x1 pwr 1
    KEBAB UFS: takeover done
    KEBAB UFS: MARK_A ring tag 0 cdb 00 len 0
    KEBAB UFS: MARK_skip noring=1, descriptor built, not ringing
    KEBAB UFS: root unavailable: 5; continuing without it

So with both run-stop registers set the host is fully ready for the first time
(`utrlrdy`, `utmrrdy`, `uicrdy` all 1) **and its error field reads 0** (confirmed
by re-reading the panel; an earlier note here said bit 4 was set, which was a
misread).  `IS` still has 0x400 pending, which the driver's write-1-to-clear
handles.

The descriptor is also built the way the v2 task book expects: `DW0`
UFS_STORAGE with DD=0 for a TUR, `DW2` = OCS sentinel 0x0f, UCD at base+0x1000
with the command UPIU at +0, the response area at +0x200 and the PRDT at +0x400
(`DW6` = 0x00800080, `DW7` offset 256 dwords, length 0).

What is left is the doorbell store itself: `MARK_A` prints and `MARK_B` never
does, so either the MMIO write to `UTRLDBR` does not retire or the controller's
fetch that it triggers wedges the interconnect before the write completes - the
two cases Test 4 of the task book is meant to separate.  The next run should
write an ordinary UFS register (e.g. `IE`) immediately before the doorbell and
print a marker after it, which shows whether plain stores to this block still
complete at that moment.

Images: `noBootLog217` is the diagnostic build (no doorbell, reaches the mount
loop).  Safe: `noBootLog204`.

## 2026-12-12 — build 218, first TEST UNIT READY

The last visible line in `IMG_20261212_093222.jpg` is `MARK_PI plain IE store retired`.
The IE write, its barriers and the IE readback returned. The photo shows no
`MARK_B`. In 218 that line evaluates DBR and IS reads before printing, and
`ufs_wr` includes a barrier after the write. The photo alone cannot separate
the doorbell write, its barrier, the two reads, or a concurrent DMA failure.

Code review found that the old SMMU probe indexed the stream match registers by
SID and the optional write changed the low bits of S2CR. Those observations do
not establish a stream match or a bypass. Also, for this zero-length TUR the
driver clears DW7 and only sets it inside the data-transfer branch, so DW7 is
already zero.

Build 219 keeps the firmware's stream configuration, reads only global SMMU
status, and adds panel markers around the first doorbell and readbacks. The
expected order is `MARK_PI`, `MARK_PRE`, `MARK_WR`, `MARK_DBR`, `MARK_B`,
then `MARK_C`. The WR line follows the existing write and its trailing barrier.

The phone's live DTB reserves [0x91b00000, 0x94000000) for
`pil_adsp_region@91b00000` with `no-map`. The old 64 KiB UFS window at
0x93000000 lies entirely inside that range. Build 219 removes that driver
path and uses kernel-allocated, physically contiguous RAM. The firmware map
still reserves the old address. The UFS driver does not use that reservation.

The 8 KiB bounce buffer needs one PRDT entry for a data transfer. The old
capacity calculation truncated to zero. Rounding up includes the entry in the
UCD clear and cache synchronization. TUR has zero transfer length and does
not use a PRDT entry. Several things changed between 218 and 219, so a changed
boot result alone cannot establish which change caused it.

Build 219 was packed with the live DTB (9,994,240 bytes) and flashed to boot_a on 2fec8ba6. Fastboot reported OKAY for writing and rebooting. Panel output and UFS command completion are pending.

## 2026-12-13 — the PHY locks and the link comes up (from firmware)

Four kernel-only attempts settled what XNU can and cannot do to this UFS PHY, and the
answer moved the PHY bring-up into firmware.

Vendor reference for this exact SoC: OnePlus OSS
`android_kernel_oneplus_sm8250` / `SM8250_R_11.0`, files
`drivers/phy/qualcomm/phy-qcom-ufs-qmp-v4.{c,h}` and `drivers/scsi/ufs/ufs-qcom.{c,h}`.
Two facts came out of comparing them with `kebab_ufs.c`:

* every PHY register offset and **both calibration tables match the vendor entry for
  entry** (76 + 45 writes, checked by resolving the symbolic offsets), so the tables
  were never the problem;
* `ufs_qcom_power_up_sequence()` runs inside
  `ufs_qcom_hce_enable_notify(PRE_CHANGE)`, i.e. with the host controller already
  stopped (`HCE=0`), and the three lane symbol clocks are only enabled afterwards
  (`ufs_qcom_enable_lane_clks`, because their source is the PHY PLL).

What each image then showed:

| image | change | result |
|---|---|---|
| 241-A | CFG1.PHY_SOFT_RESET as a vendor-style pulse (assert, 200 us, deassert) | prints `cfg1 before 0x…` and then nothing: **a store to REG_UFS_CFG1 never retires from XNU** once the QSERDES PLL is reset |
| 242-A | never assert CFG1; PHY window only; stop when the PCS is not ready | `cfg1 entry 0x81c0052c bit1 0` — the PHY reset is **already released** at boot; tables and SerDes start complete; the first read of `phy+0x0d80` stalls |
| 243-A | `HCE=0` before the PHY sequence, symbol clocks deferred, HCS probe after SerDes | `hce stop 0x1 -> 0x0` works, `hcs after serdes 0x0`, `0x0d80` still stalls |
| 244-A | same kernel, `kebab238a=1` (skip the PCS check) | stalls right after `host reset`: after the SerDes start **even a CFG1 load** stalls |
| **245-A** | **whole PHY bring-up in `KebabUfsClockDxe`** (CFG1 pulse, 76+45 tables, SerDes start, PCS poll, QUNIPRO), XNU runs the adopt path | **link up** |

245-A, from the console:

    KEBAB UFS: takeover HCE 0x1 HCS 0x01cf IS 0x400 RSR 0x1 TRSR 0x0 DBR 0x0 TDBR 0x0
    KEBAB UFS: start lists
    KEBAB UFS: HCS 0x000001cf dp 1 utrlrdy 1 utmrrdy 1 uicrdy 1 err 0x0 pwr 1
    KEBAB UFS: MARK_234A linkstartup done i=1 IS 0x0 (was 0x0)
    KEBAB UFS: MARK_231_PRE ringing slot 0      -> 900E (33 s into the boot)

So the host is ready with **no error field**, UIC link startup returns with no UIC error,
and the first doorbell still wedges the interconnect — the same data-path wall as
`noBootLog231-S`/`232-B`/`233-A`, but this time with a live link. 246-A repeated it with
the DMA moved into the firmware-reserved 0x94000000 window and crashed identically, so
the DMA address is not the variable.

Durable rules this leaves behind:

* **XNU must not write `REG_UFS_CFG1`** (0x0dc): the store does not retire after the PLL
  reset, and after the SerDes start even a load stalls. PHY soft reset and the QUNIPRO
  select have to happen in firmware.
* **`phy+0x0d80` (PCS_READY) cannot be used as a lock indicator from XNU**: the read
  stalls the bus. Use the controller state (HCS ready bits, UIC link startup status)
  instead.
* the firmware path works: `SiliciumPkg/Drivers/KebabUfsClockDxe/KebabUfsClockDxe.c` now
  carries `KebabUfsPhyBringUp()` with the tables inlined and logs `[KUFSPHY]` lines. It
  runs the PHY sequence on **every** boot, so older kernel images now boot against an
  already-initialised PHY.

Safe image with the link up and no doorbell: `noBootLog247-S` (firmware PHY, adopt path,
`kebab234a=1`, no `kebab231s`).  It reaches the mount loop with `HCS err=0`.

Next candidates for the data path, in order: program the vendor's UniPro core clock
attributes (`DME_VS_CORE_CLK_CTRL`, `PA_VS_CORE_CLK_40NS_CYCLES`) and
`PA_LOCAL_TX_LCC_ENABLE = 0` before link startup (all of them DME writes, so they can go
into the same firmware driver), and only then go back to the XPU/NoC/BCM layer, which
still has no register map.

## 2026-12-13 evening — DME is not available, and the data path is the only gate

After 245-A proved the link can come up, four more images chased the doorbell wedge
through the UniPro/DME layer.  All four closed it off:

| image | change | result |
|---|---|---|
| 246-A | DMA in the firmware-reserved 0x94000000 window (below 4 GiB) | identical 900E at the first doorbell |
| 248-A | DME_RESET + DME_ENABLE + three DME_GETs + `PA_LOCAL_TX_LCC_ENABLE = 0`, issued from the firmware DXE | kernel stops right after `MARK_230_TUR_LAYOUT_OK_NO_RING`, **before** its own UIC access: the DXE UIC command left the engine unusable |
| 249-A | same but without DME_RESET/ENABLE (GETs + the LCC write only) | same stop, so *any* UIC command from DXE is fatal to the kernel's later UIC use |
| 250-A | DME code moved into the kernel, right before the link startup (LCC write + three DME_GETs) | **panic** right at that point, `900E` 36 s in: UIC DME_GET/DME_SET (opcodes 0x01/0x02) wedge this controller, while DME_LINKSTARTUP (0x16) completes normally |

The firmware log also settles the PHY question for good: `KebabUfsClockDxe` reports

    [KUFSPHY] pcs raw 1 ready 1 at 0 ms

i.e. the PCS reports ready on the **first** read, immediately after the SerDes start.
The PHY is locked; XNU simply cannot read `phy+0x0d80` (that path stalls from the kernel,
see 242-A/243-A).  So the PHY, the clocks, the reference clock and the link are all
confirmed good, and the remaining failure is exactly the first descriptor fetch.

State left behind: kernel DME code reverted, firmware keeps `KebabUfsPhyBringUp()`,
`boot_a` = `noBootLog247-S` (firmware PHY + adopt path + link startup, no doorbell, reaches
the mount loop, `HCS err=0`).

What is left for the data path, in order of cost:

1. find out *why* the fetch wedges: the store to `UTRLDBR` with a running list has never
   retired.  A cheap next probe is to ring the **task management** doorbell (`UTMRLDBR`)
   instead, which fetches a different descriptor through the same master: if it retires,
   the UTRL path specifically is broken; if it also wedges, it is the master's DRAM
   access;
2. firmware-side `ufs_qcom_enable_hw_clk_gating()` and the UTP CGC bits
   (`UTP_TASK_REQ_LIST`-side clock gating), which the vendor enables after link startup;
3. only then the XPU/NoC/BCM layer, which still has no register map in the material at
   hand.

## 2026-12-13 late — what upstream does, and the one gap that is left

Comparing with mainline (`drivers/ufs/host/ufs-qcom.c`, `arch/arm64/boot/dts/qcom/sm8250.dtsi`)
turned up three things this port never does.  Two are now measured, one is left.

1. **Interconnect (NoC/BCM) bandwidth vote — the remaining gap.**
   `ufs_qcom_icc_init()` acquires the two paths the sm8250 DT names

       interconnects = <&aggre1_noc MASTER_UFS_MEM 0 &mc_virt SLAVE_EBI_CH0 0>,
                       <&gem_noc MASTER_AMPSS_M0 0 &config_noc SLAVE_UFS_MEM_CFG 0>;
       interconnect-names = "ufs-ddr", "cpu-ufs";

   and calls `icc_set_bw()` with the **maximum** bandwidth *before* the controller and the
   device are initialised (the driver comments that a minimal vote would do for
   initialisation, but a max vote makes it faster).  The vote is re-programmed per gear.
   This port has no RPMh/ICC capability at all, so the UFS master's DDR path is never
   voted.  The firmware log even carries `failed to get DDR Speeds! Status = Aborted`,
   i.e. the firmware cannot query DDR speeds either.

2. **SMMU streams — measured, not the gate, but real.**
   Upstream lists `iommus = <&apps_smmu 0x0e0 0>, <&apps_smmu 0x4e0 0>` for the UFS node.
   Mu-Silicium's `KonaPkg/.../PlatformSec.c` instead calls

       ArmSmmuDetach (MdpStreams = {0x820,0x821,0x822,0xC20,0xC21,0xC22}, ...);

   and `ArmSmmuDetachAll()` sets `S2CR = FAULT` and clears `SMR.VALID` for every other
   valid stream, so the UFS SIDs end up detached.  `KebabUfsClockDxe` now re-opens both as
   **bypass** (`SMR = VALID | sid`, `S2CR = TYPE_BYPASS`), which the firmware log confirms:

       [KUFSMMU] sid e0 slot 2 after smr 800000e0 s2cr 10000

   The doorbell still wedges at `MARK_231_PRE` with that in place, so the SMMU detach is
   not what stalls the descriptor fetch — but it had to be fixed anyway for XNU to DMA at
   all, and it explains why nothing ever faulted (`sgfsr` stayed 0: a detached stream just
   never completes).

3. **UniPro/DME tuning — cannot be done here.**
   Upstream clears `PA_LOCAL_TX_LCC_ENABLE` before link startup and programs
   `DME_VS_CORE_CLK_CTRL` / `PA_VS_CORE_CLK_40NS_CYCLES` per gear.  248-A/249-A show that
   UIC commands issued from the firmware DXE leave the engine unusable for the kernel, and
   250-A shows `DME_GET`/`DME_SET` from the kernel panic outright; only
   `DME_LINKSTARTUP` (0x16) completes.  This layer is therefore closed until the UIC
   command path itself is understood.

So the single remaining difference between this port and a working upstream stack is the
`icc_set_bw("ufs-ddr", ...)` vote.  Doing it needs the RPMh BCM interface, which this
project has already located but not called: `KebabRpmhProbeDxe` prints
`status 0 / iface 0xb2f9b0d8` and the vtable RVAs `0xd5a4 0xd5bc 0xd5f8 0xd634 0xd678
0xd6bc 0xd700`, and the vendor kernel's `icc-rpmh`/`bcm-voter` data holds the BCM node ids
for `MASTER_UFS_MEM -> SLAVE_EBI_CH0`.  That is the next piece of work.

---

## 2026-12-18/19 — boot image firmware FDT, upstream sync

The format-2 boot image is accepted when the boot image's firmware FDT is the
handset's own live device tree (787,882 B, sha256 8ba6ed34...). These tests ran
with the build tree at UniXNU 46e73313; `v-olddtb.img` was built from the same
kernel and payload as `format2-boot.img`, with the live tree as the boot image DTB.

| image | kernel / ramdisk / boot DTB | result |
| --- | --- | --- |
| `noBootLog251-A-boot.img` (sha256 bead2a54...) | old-fw kernel + 73 MiB FD, embedded payload, no ramdisk, live DTB | UniXNU menu |
| `noBootLog247-S-boot.img` (sha256 61eca754...) | as 251-A without the SMMU bypass | UniXNU menu when flashed directly; an earlier run on 2026-12-18 after `set_active a` failed and was not reproduced |
| `v-olddtb.img` (sha256 65d43b4e...) | new kernel 2d093b3c, 3 MiB FD, uefi-chunks ramdisk 7,648,240 B, live DTB (787,882 B) | UniXNU menu with the xnu entry |
| `format2-boot.img` (sha256 da0cf4d7...) | same new kernel/FD/ramdisk, format-2 hardware.dtb (1,837 B) | returns to fastboot, no menu (clean slot, 2026-12-19 08:38) |
| image with `Mu-Silicium/Resources/DTBs/kebab.dtb` (sha256 1ec75ba9...) | same new kernel/FD/ramdisk, Mu-Silicium firmware tree (912,906 B) | returns to fastboot (2026-12-19 08:48) |

The `slot-unbootable` flag is set after an ABL rejection and `fastboot set_active a`
clears it; the stock ColorOS 14.0.0.602 `boot_a` image from the 9008 package
(`stock-boot.img`, sha256 CB4E546F...) booted to its recovery on 2026-12-18. No
partition other than `boot_a` was written in these tests.

On 2026-12-19 the UniXNU fork was fast-forwarded to upstream `d85c45e8`, the
`uefi-kebab` fork merged Mu-Silicium upstream `01ab3b32` (fork `fe6fb2bf`), and the
framework submodules moved to the synced pins. `scripts/package.sh` was replaced
by the upstream `templates/package.sh` verbatim, the workflow pins moved to the
two synced commits, and `docs/patches/darwinboot-kebab.patch` was rebased to
DarwinBoot `f4fda81` (upstream now retries `GetMap` 16 times; the DRAM-base
`AllocateWindow` preference and the 16 `ExitBootServices` retries remain). The
boot image firmware FDT is now staged by the firmware preflight from
`.cache/firmware/live.dtb` into `device-tree/firmware.dtb`; the format-2
`dts/kebab.dts` feeds only the common ADT generator.

### 2026-12-19 source-kernel build

`scripts/package.sh --os 17 --uefi ../uefi-kebab` at device commit `c161729e...`,
with upstream UniXNU `d85c45e8` and `uefi-kebab` `fe6fb2bf`, completed:
`kernel.macho` `2d093b3c...` (46,956,544 B), `payload.img` `812bb10c...`
(67,108,864 B), `boot.img` `f42cf528...` (10,326,016 B; firmware FDT
`8ba6ed34...`, FD `35b0360f...`). The manifest records ArmCpu `1e2da726`,
ArmDTPlatform `e8bd8d5`, DarwinBoot `f4fda813` and XnuPrelink `6f4a567b` from
the synced framework. The image was flashed to `boot_a` on the KB2000 on
2026-12-19 08:56; the handset left fastboot without a 900E crash port.

The 2026-12-19 built image (`boot.img` sha256 `f42cf528...`) reached the UniXNU
menu on the KB2000. The xnu entry started the source-built kernel (`2d093b3c...`)
with the format-2 ADT; the photo below records the reached stage.

### 2026-12-19 XNU launch from the xnu entry

Selecting xnu on the 2026-12-19 build (`boot.img` sha256 `f42cf528...`,
`kernel.macho` `2d093b3c...`, format-2 ADT) starts the kernel. The panel reaches
`bsd_init` and `vfs_mountroot`, then repeats:

    KEBAB UFS: root unavailable: 22; continuing without it
    KEBAB: mark113
    setconf: IOFindBSDRoot returned an error: setting rootdevice to 'sda'.
    KEBAB: setconf returned
    KEBAB: mark75
    KEBAB: mark116
    KEBAB: vfs_mountroot enter rootdev 0x6000000
    bdswp: open failed 19 for dev 0x6000000
    vfs_mountroot: can't setup bdevp
    KEBAB: bdevp failed 19
    KEBAB: vfs_mountroot -> 19
    cannot mount root, error = 19
    KEBAB: setconf enter

The UFS probe reports `HCS 0x1cf` and `root unavailable: 22`; the old-fw kernel
logs reported `root unavailable: 5`. No panic is visible; the loop repeats.
Screenshot `17976430116617942085363396796414.jpg`, sha256
`651f78c354839f919c3818156fe1da6f7438208f12c31134917ca540399fc16e`, captured
2026-12-19 09:17. The missing `ufs-ddr` interconnect vote remains the next gate.

---

## 2026-12-19 (later) — UEFI UFS stack and normal XNU UTRL flow

The vendor `UFSDxe` failed in its entry point, so until now ABL was the only
component that had ever brought UFS up. Firmware commit `35b4ab2` in
`uefi-kebab` replaces that path:

* `QcomUfsDxe` (adapted from GFander/kebab-UEFI) is the host adapter for the
  EDK2 `UfsPassThruDxe`, `ScsiBusDxe` and `ScsiDiskDxe` stack;
* the three EDK2 modules are built into the kebab DSC/FDF after
  `KebabUfsClockDxe`, and `UFS UFS REGS` (0x01D80000, 0x20000) is in
  `MemoryMapLib`;
* the vendor `Binaries/kebab/QcomPkg/Drivers/UFSDxe` is disabled in
  `APRIORI.inc` and `DXE.inc`.

`QcomUfsDxe` keeps `SkipHceReenable=TRUE`, sets `SkipLinkStartup=FALSE` so EDK2
issues `DME_LINKSTARTUP`, and carries `[KUFSUFS]` debug traces. The build's
`FVMAIN.inf` lists `QcomUfsDxe`, `UfsPassThruDxe`, `ScsiBusDxe` and
`ScsiDiskDxe`; the old vendor-UFSDxe FFS directory is stale and is not in the
final FV. The menu still boots with this firmware.

| image | kernel | firmware FD | boot arguments (UFS-relevant) | result |
| --- | --- | --- | --- | --- |
| `ufs-stack-test-fda9930-boot.img` | `2d093b3c...` | `b9b4c926...` | `kebab225mode=2 kebab226d=1 kebab231s=1`, `kebabgcc=1` | menu then `MARK_231_PRE ringing slot 0` -> USB 900E |
| `ufs-normal-test-f40dfe76-boot.img` | `251b7a17...` | `5a5a1777...` | none (normal UTRL default), `kebabfwlogfull=1`, no `kebabgcc` | menu then `MARK_PRE ringing slot 0` -> USB 900E |

The second image uses a new board XNU patch,
`patches/xnu/10063-kebab-ufs-normal.patch`: with no diagnostic boot arguments
the UFS driver defaults to the normal UTRL mode, the takeover no longer requires
`kebab_226d`, the task-management list base is left alone unless
`kebabutmrl=1` (or a non-mode-2 diagnostic path), mode 2 sets the UTRD
interrupt bit (bit 24), and `kebabfwlogfull=1` makes the firmware-log dump scan
the whole ring. This is the normal flow the working reference driver uses; it
still stops at the first UTRL doorbell.

**Result.** Neither the UEFI UFS stack nor the normal XNU UTRL flow unblocks the
first doorbell. Whether the UEFI stack itself binds/reads UFS is unconfirmed:
the firmware log dump at the start of `kebab_ufs_init()` is quickly scrolled off
by the later UFS/mountroot output, and the proposed stop-after-dump option was
not built. That check comes before concluding that the remaining gap is only the
`ufs-ddr` interconnect vote. The 2026-12-19 upstream-sync image without any
attempted doorbell remains the safe fallback for reaching the menu and the
`bsd_init`/`vfs_mountroot` loop.

## 2026-12-20 — stop-after-firmware-log diagnostic

The stop option was added and built, but has not been run on the handset.

* `10063-kebab-bringup.patch` now parses `kebabfwlogstop=1` right after the first
  `kebab_fwlog_dump()` in `kebab_ufs_init()`: it calls `kebab_fwlog_ufs()`, which
  reprints every firmware-log line containing `ufs`/`UFS` (the `[KUFSUFS]` traces
  and `Ufs`/`UfsPassThru` errors) as `FWU| ...`, repaints the last lines with
  `kebab_log_dump_top()`, and loops before the host reset and the first
  doorbell. `board.toml` and `package/unixnu.toml` boot args now
  include `kebabfwlogstop=1` alongside `kebabfwlog=1 kebabfwlogfull=1`.
* Native build `analysis/build-fwlogstop-20261220.log` (exit 0) produced
  `analysis/fwlogstop-60a05d38-boot.img` (boot `60a05d38...`, kernel.macho
  `ef7154c3...`, firmware FD `40577d23...`, payload `07b53330...`). The old
  diagnostic images and the fallback are unchanged.
* Expected read on the stopped panel: `[KUFSUFS] step 7` plus platform-callback
  phases prove `QcomUfsDxe` installed and `UfsPassThruDxe` reached the HCE/link
  phases; absence of all `FWU|` lines means the driver never ran, and a failure
  line names the halt point. This has to be photographed before deciding between
  fixing the UEFI stack and adding the `ufs-ddr` vote.

**Hardware result (2026-12-20, image `fwlogstop-60a05d38-boot.img`).** The
handset booted the menu, auto-selected xnu and stopped on the `kebabfwlogstop`
screen. The firmware log contains `[KUFSUFS] step 1`..`step 7`,
`QcomUfsDxe install, skipHce=1 skipLink=0`, and
`[KUFSUFS] platform callback phase 0`, `1`, `2` — the PreHce, PostHce and
PreLinkStartup callbacks — followed by

```
UfsControllerInit: Device Detection Fails, Status = Device Error
Ufs Host Controller Initialization Error, Status = Device Error
```

There is no phase 3 (PostLinkStartup) and no UFS read. So `QcomUfsDxe` installs
and `UfsPassThruDxe` binds and reaches the link-startup step, but
`UfsDeviceDetection` fails; the stack does not bind/read UFS. The PHY log in the
same boot still reports `pcs ... ready 1 at 0 ms` (the clock/PHY/SMMU lines are
in the `FWK|` part of the ring). The photos are in `wifi_drop/`; the readable
one is `17977678161663616455581683118764.jpg` (sha256 `673b9275...`).

The next build adds `[KUFSERR]` prints to the `UfsPassThruDxe` UIC command
failures (UCRDY/UCCS wait, UCMDARG2 result and HCS/IS at device detection) via
`Resources/MuPatches/mu-basecore-kebab.patch`; image
`analysis/ufsdiag-42c156ba-boot.img` (same kernel and payload, firmware FD
`ed4360ca...`) has not been flashed yet.

**Hardware result 2 (2026-12-20, image `ufsdiag-42c156ba-boot.img`).** The
firmware diagnostic printed

```
[KUFSERR] UIC opcode 0x16 result 0x1 arg2 0x1 arg3 0x5
[KUFSERR] DeviceDetection: linkstartup status Device Error
UfsControllerInit: Device Detection Fails, Status = Device Error
```

`0x16` is DME_LINKSTARTUP. The command completes (`UCCS`) but `UCMDARG2[7:0]`
is `0x1`, which EDK2 maps to UIC control command FAILURE, so EDK2's
`UfsDeviceDetection` returns `EFI_DEVICE_ERROR` before reading HCS/DP. This
also corrects the earlier note that DME_LINKSTARTUP "completes normally": the
kernel only waited for `UCCS` and never checked `UCMDARG2`, so the failure
result was missed. HCS still reports DP from ABL/`KebabUfsClockDxe`
(`[KUFSPHY] cfg1 qunipro ... hcs 10F`), i.e. the link is already up and the
controller rejects a second link startup. Photos:
`wifi_drop/IMG_20261220_200527.jpg` (sha256 `6e7dfbaa...`),
`IMG_20261220_200547.jpg` (`13b1f7f9...`), `IMG_20261220_200555.jpg`
(`169e971f...`).

Follow-up build: `QcomUfsDxe` sets `SkipLinkStartup = TRUE` to adopt the existing
link, and `UfsPassThru.c` gained `[KUFSOK]` milestone prints (`controller init
ok`, `NOP IN ok`, `device init ok`, LUN mask, `ExtScsiPassThru installed`) and
`UfsDeviceDetection` prints HCS/IS/DP when it skips. Image
`analysis/adoptlink-c941e2b5-boot.img` (boot `c941e2b5...`, firmware FD
`ee9bd00b...`, kernel.macho `ef7154c3...`, payload `07b53330...`); firmware-only
build log `analysis/build-adoptlink-firmware-20261220.log` (exit 0).

**Hardware result 3 (2026-12-20, image `adoptlink-c941e2b5-boot.img`).** The
handset dropped to 900E (USB `05c6:900e`) during the UEFI stage: the kernel
never reached `kebabfwlogstop`, and no UEFI screen photo was captured, so the
exact last `[KUFSOK]` milestone is not known. Skipping the link startup let the
stack move past `UfsDeviceDetection`; the most likely halt is the first UTRL
doorbell (`UfsExecNopCmds`), the same data-path wall the kernel sees. The phone
was reflashed to the safe fallback
`analysis/fallback-new-upstream-f42cf528-boot.img` (boot_a).

## 2026-12-20 — upstream sync

The framework fork was merged with upstream UniXNU `main` `f10b5e9`
(`ArmCpu` `13a27d44`, `DarwinBoot` `28bf7ae`, `XnuPrelink` `53ff597`) and
pushed as `389c87d`; it also carries the Linux host fixes (`UNIXNU_XCRUN`,
`UNIXNU_TCSH` and the header-v2 `--dtb` argument). `uefi-kebab` merged
Mu-Silicium upstream `08e225d` and was pushed as `b271003`. The device workflow
now pins those upstream revisions, `docs/patches/unixnu-bootimg-dtb.patch` is
rebased to `f10b5e9`, and `docs/patches/darwinboot-kebab.patch` applies cleanly
to `28bf7ae`.

`scripts/package.sh --os 17 --uefi ../uefi-kebab --check` passed (3 XNU patches,
configuration, OS profile), and a full native build
(`analysis/build-sync-20261220.log`, exit 0) produced
`analysis/sync-7b1f10a7-boot.img` (boot `7b1f10a7...`, firmware FD
`0d936747...`, payload `a117ffa1...`). `kernel.macho` stayed
`ef7154c3...`, so the component bumps did not change the linked kernel. The
image was not flashed.

## 2026-12-21/22 — kernel UFS path, SMMU bypass banks and RPMh BCM vote

The 2026-12-20/21 flash cycle separated the data-path layers. The observations
below are from the handset unless marked otherwise.

* **SMMU bypass context banks made the doorbell store retire.** The first
  kernel image with `KebabUfsClockDxe`'s bypass context bank mapping
  (`analysis/kerneltest-d2010e3f-boot.img`, firmware FD `233f960a...`, kernel
  `ef7154c3...`) reached `KEBAB UFS: MARK_WR doorbell write and barrier
  returned`. Before that, the doorbell store itself never returned. The
  controller still did not clear `UTRLDBR` (`DBR=0x1`), so the descriptor fetch
  remained the block.
* **UEFI stack removal and the UTRD PRDT base.** `kerneltest2` (firmware
  `b928759e...`, kernel `a429642f...`) removed `QcomUfsDxe`,
  `UfsPassThruDxe`, `ScsiBusDxe` and `ScsiDiskDxe` from the kebab DSC/FDF and
  set the UTRD `DW7` PRDT base (`0x01000000`) even for a zero-length command.
  It showed the same `MARK_DBR` / `MARK_B` / `MARK_C` values (DBR 1, IS 0)
  and then stopped.
* **Kernel-side SMMU mapping.** `kerneltest3` (`17acc171...`, kernel
  `cc0567d6...`) mapped the two streams itself after takeover. The kernel log
  showed `0xe0` slot 2 -> bank 73 and `0x4e0` slot 3 -> bank 72 with
  `CBAR=0x10000`, `CBA2R=1`, `SCTLR=0`, and `SMMU IDR2=0x5111` (36-bit address
  widths). The doorbell store retired, DBR stayed 1, and the kernel recorded
  no SMMU fault (`gfsr=0`, `syn0=0`, `syn1=0`).
* **Clock requests, ICE and ordering.** `kerneltest4` (`ccd4713d...`, kernel
  `ed1554e5...`) enabled CFG2 (`0x3f011300` -> `0x3f0113ff`) and AH8
  (`0x0` -> `0x3c`) and booted with `kebabgcc=1`; the GCC branch readbacks were
  already `0x221`/`0x1` and the roots reported `0x2`. `kerneltest5`
  (`f6cf30fa...`, kernel `fbdb93dc...`) confirmed ICE `bypass=0x80000000`,
  `ctrl=0`, `bist=0`; the SMMU fault registers still read zero after the
  doorbell. `kerneltest6b` (`79b3cafb...`, kernel `63cd24d1...`) moved the
  SMMU mapping and CFG2/AH8 writes before `start lists` and kept the ordinary
  high DMA address; the result was unchanged (`DBR=0x1`).
* **Low-DMA diagnostic.** The `kebab233a` boot arg had been parsed after the
  DMA allocation, so earlier low-window tests never actually ran. After moving
  the parse, `kerneltest6` (`dee0e434...`, kernel `63cd24d1...`) entered the
  firmware-reserved `0x94000000` window, but the device-mapped window hit the
  known `bzero()`/`dc zva` data abort before the first command. `IDR2=0x5111`
  confirms the SMMU accepts 36-bit addresses, so the low window is unnecessary
  for the current failure.
* **NOP-first.** `kerneltest7b-val` (`ab3c4e07...`, kernel `0ecc9329...`) sent
  an all-zero UCD transport NOP OUT before the first TUR. `NOP_PRE` and
  `NOP_WR` printed, the store returned, and `DBR` was still `0x1`; the
  controller fetch is not tied to the command UPIU type.
* **RPMh BCM vote, first attempt.** `kerneltest8-bcm` (`2ec74189...`, kernel
  `dc13210b...`) read the command database (`cmd-db` `0x80860000`, magic
  `0x0c0330db`), mapped the apps RSC at `0x18220000` (drv-2), and sent the
  `ufs-ddr` BCM vote. The log reached
  `KEBAB BCM: SN7 addr ... levels 4 [...]` and then stopped before the
  `SN7 vote ...` line. The TCS readback before the write showed `control
  0x01000000`; the exact TCS trigger/busy handling and whether the vote itself
  can complete are still open. The kernel was changed to read both TCS0 and
  TCS1, choose an idle TCS, clear `TRIGGER` then `AMC ENABLE` in the
  U-Boot/Linux order, and poll `IRQ_STATUS`; that build was interrupted before
  it was finished, so the revised sequence had not been flashed at the time of
  this commit.
* **Image state.** The last flashed image at this commit is
  `analysis/kerneltest8-bcm-2ec74189-boot.img`. The safe fallback remains
  `analysis/fallback-new-upstream-f42cf528-boot.img`.

## 2026-12-22 — upstream sync, firmware and record refresh

Upstream was merged before the progress commit:

* `UniXNU` merged upstream `484b8a6` as `745b26d`. The merged gitlinks carry
  `XnuPrelink` `c9082c97`, `AppleKeyStoreState` `f08daaa` and the component
  pins recorded in `components.toml`; the local fork's Linux host build fixes
  remain. `docs/patches/unixnu-bootimg-dtb.patch` still applies to upstream
  `484b8a6`, and `darwinboot-kebab.patch` still applies to DarwinBoot
  `28bf7ae`.
* `Mu-Silicium` (`uefi-kebab`) merged upstream `96d84de` and committed
  `a707a02`: the UEFI UFS stack is removed from the kebab DSC/FDF,
  `KebabUfsClockDxe` uses SMMU bypass context banks, and
  `Resources/MuPatches/mu-basecore-kebab.patch` was rebased. The UEFI
  diagnostics for the removed stack were dropped from the patch, and the
  Event.c group-event hunk is now upstream, leaving the ExitBootServices
  notification guard. The synced firmware builds as FD `c482a4ca...`; since
  this host lacks `libuuid-devel`, the host BaseTools build needed the UUID
  headers from a locally extracted RPM (the source and patch are unchanged).
* The new Mu-Silicium `Common/Mu` needs the `DeviceStateLib` definitions from
  newer Mu_Basecore, while the framework `edk2` feed still pinned
  `cfb93724`; the first firmware build failed in
  `ColorBarDisplayDeviceStateLib.c` on missing
  `DEVICE_STATE_PLATFORM_MODE_8/9/10`. The device `feeds.toml` and
  `unixnu.lock` now override the `edk2` source to Mu_Basecore `e6a6ed8`
  (release/202608), and the firmware build succeeds with that feed.

## 2026-12-22 — BCM TCS1 votes complete; the first UFS command still blocks

The revised TCS sequence was built as `kerneltest9` (boot `1f084cca...`,
kernel `7dc66c26...`, firmware FD `c482a4ca...`). It selected TCS1
(`ctrl 0x10000`, `status 0x1`, `cmden 0x0`; TCS0 had `ctrl 0x1010000`,
`status 0x1`, `cmden 0x3`) and printed
`KEBAB BCM: SN7 prectrl 0x10000 -> 0x10000`, then stopped. The TCS readback
showed the kernel had set `IRQ_ENABLE` from `0x1` to `0x7`; the first vote was
not allowed to complete because the AP output of that TCS would raise an
interrupt XNU has no handler for.

The kernel was changed to leave `IRQ_ENABLE` untouched, poll `CMD_STATUS` and
the TCS idle status, and print `armed` / `triggering` / `triggered` markers.
That build is `kerneltest10` (boot `6eca5a74...`, kernel `5412ae9b...`,
firmware FD `c482a4ca...`). It reached every BCM vote:

```
KEBAB BCM: tcs0 ctrl 0x1010000 status 0x1 cmden 0x3 wait 0x0 cmdst 0x0
KEBAB BCM: tcs1 ctrl 0x10000 status 0x1 cmden 0x0 wait 0x0 cmdst 0x0
KEBAB BCM: using tcs1
KEBAB BCM: SN7 addr 0x20044 levels 4 [1650 8 1 0] vote 0x3fff value 0x6fffffff
...
KEBAB BCM: SN7 done 1 cmdst 0x10101 status 0x1 irq 0x0 ctrl 0x0
...
KEBAB BCM: SN11 done 1 cmdst 0x10101 status 0x1 irq 0x0 ctrl 0x0
```

`SN0`, `SH0`, `MC0` and `ACV` completed the same way. The votes therefore do
retire (`IRQ_STATUS` stayed zero; `CMD_STATUS` reached `0x10101` and the TCS
returned to idle). The sequence then printed:

```
KEBAB UFS: NOP_PRE ringing slot 0
KEBAB UFS: NOP_WR doorbell write returned, DBR 0x1
```

The operator confirmed the `DBR` value is `0x1` and there is no line below it
(the console is static, and USB never returns). The first UFS command still
does not complete; the controller's subsequent register read or its descriptor
fetch never returns. Photos: `wifi_drop/1797950246888255972728498012503.jpg`
and `wifi_drop/17979505637808833036248061123150.jpg`.

The remaining differences from the Linux path are now narrower. The live DTB
describes two UFS bus paths in `qcom,msm-bus,vectors-KBps` (2 paths, 26 cases),
matching Linux's `ufs-ddr` and `cpu-ufs` interconnect names:

* `ufs-ddr`: UFS master to EBI. Its BCMs are `SN7`, `SN0`, `SH0`, `MC0` and
  `ACV`; the kernel voted all five plus `SN11`. `ACV` is an enable-mask BCM
  (`BIT(3)`), so the Linux vote is `vote_x=0`, `vote_y=8`, not the max/max
  encoding used in this run.
* `cpu-ufs`: APSS to `SLAVE_UFS_MEM_CFG`; the matching provider path adds
  `SH4` (APSS `chm_apps`) and the config-NOC `CN0` (with `SN11`). Those BCMs
  were not voted in this run.

The next test adds `SH4` and `CN0`, uses the ACV enable mask, and keeps the
successful TCS1 sequence. The last flashed image is `kerneltest10`; the safe
fallback is `analysis/fallback-new-upstream-f42cf528-boot.img`.

## 2026-12-22 — all eight BCM votes complete; the host fetch still stalls

The next build, `kerneltest11` (boot `3f8643a7...`, kernel `3efcc244...`,
firmware FD `c482a4ca...`), added `SH4` and `CN0` and changed ACV to
`vote_x=0`, `vote_y=8` (`value 0x60000008`). The photos show all eight votes
completing:

```
KEBAB BCM: SN7 done 1 cmdst 0x10101 status 0x1 irq 0x0 ctrl 0x0
...
KEBAB BCM: ACV addr 0x5007c levels 1 [1 0 0] vote_x 0x0 vote_y 0x8 value 0x60000008
...
KEBAB BCM: SH4 done 1 cmdst 0x10101 status 0x1 irq 0x0 ctrl 0x0
...
KEBAB BCM: CN0 done 1 cmdst 0x10101 status 0x1 irq 0x0 ctrl 0x0
KEBAB UFS: NOP_PRE ringing slot 0
KEBAB UFS: NOP_WR doorbell write returned, DBR 0x1
```

There is no `NOP_DONE` or timeout line below it (photos
`wifi_drop/17980338803151603411972527550225.jpg` and
`wifi_drop/17980339193244461688536579973286.jpg`). The BCM votes are therefore
complete for both Linux paths, but the controller still cannot complete the
first UFS fetch. The next differences are in the host/request-list state, not
the RPMh vote:

* The working reference production path (OnePlus 8 Pro `Sm8250Ufs`, and the
  working 8T `kebab_ufs`) does not vote BCMs or write CFG2/clk_req in the
  kernel.
* The 8 Pro production path installs **both** `UTRLBA` and `UTMRLBA` while both
  lists are stopped, then starts only `UTRLRSR`; our mode-2 path stops the task
  list but leaves the firmware's `UTMRLBA` in place.
* The 8 Pro production path disarms the AH8 idle timer (`0x18=0`); our kernel
  currently writes 0xfc/0xe0 (clk_req/CFG2) but never reads or clears 0x18.
* The working 8T driver's first command is a TUR with UTRD `DW0` bit 24 set;
  the current `kerneltest10`/`kerneltest11` first command is a NOP OUT with
  that bit clear.

The next test sets both list bases, disarms AH8, and adds boot-arg switches
for the CFG2/clk_req writes and the NOP-first choice so the two reference
shapes can be compared without another kernel build. The last flashed image is
`kerneltest11`; the safe fallback is
`analysis/fallback-new-upstream-f42cf528-boot.img`.

## 2026-12-23 — vendor UFSDxe reaches the kernel; both list bases still do not unblock the fetch

Three images tested the firmware-side UFS initialization and the remaining
request-list differences:

* `kerneltest12` (boot `cc1bc061...`, kernel `3efcc244...`, firmware FD
  `ab773f91...`) re-enabled the vendor `UFSDxe` together with `TzDxeLA` and
  `PILDxe`. The handset showed **no menu and no USB**: the TZ chain black-screened
  before the menu. Those two modules were removed again.
* `kerneltest13` (boot `e785bde4...`, kernel `3efcc244...`, firmware FD
  `9cee0e4d...`) kept only the vendor `UFSDxe`. It reached the kernel; the
  photos show the UFSDxe host state, all eight BCM votes completing, and the
  kernel's target/readback mismatch for the task-management base:

```
KEBAB UFS: install UTRLBA 0x206f30000 UTMRBA 0x206f33000
KEBAB UFS: readback UTRLBA 0x206f30000 UTMRBA 0x9a126000
...
KEBAB UFS: NOP_PRE ringing slot 0
KEBAB UFS: NOP_WR doorbell write returned, DBR 0x1
```

  The firmware's UFSDxe left its own task-management list at `0x9a126000`; the
  production normal patch made `UTMRLBA` conditional on `kebabutmrl`, so the
  kernel never overwrote it. The UFS host's own SMMU mapping was already the
  `0x0e0`/bank 73 and `0x4e0`/bank 72 bypass-context form before the kernel
  mapped it again. That mapping was installed by the firmware's
  `KebabUfsClockDxe`, which runs after UFSDxe (UFSDxe is in `APRIORI DXE`;
  `KebabUfsClockDxe` has `Depex TRUE` and is later in the FDF), so it is not
  evidence of UFSDxe's original HALIOMMU domain. The photos are
  `wifi_drop/17980372871718171528660849784466.jpg` and
  `wifi_drop/17980373130202678371089937632273.jpg`.
* `kerneltest14` (boot `51c9a076...`, kernel `45ada596...`, firmware FD
  `9cee0e4d...`) made the kernel always install both bases, disarmed the AH8
  idle timer, and used `kebabsmmu=1 kebabclkreq=0` with no BCM vote. The photo
  confirms both bases read back correctly and the timer is zero, but the first
  NOP still stops at the same point:

```
KEBAB UFS: install UTRLBA 0x206f30000 UTMRBA 0x206f33000
KEBAB UFS: readback UTRLBA 0x206f30000 UTMRBA 0x206f33000
KEBAB UFS: smmu idr0 0x4c017e57 idr1 0x6000004a idr2 0x5111
KEBAB UFS: smmu sid 0xe0 slot 2 bank 73 before 800000e0/00000049 after 800000e0/00000049 cbar 10000 cba2r 1 sctlr 0
KEBAB UFS: smmu sid 0x4e0 slot 3 bank 72 before 8000004e0/00000048 after 8000004e0/00000048 cbar 10000 cba2r 1 sctlr 0
...
KEBAB UFS: cfg2 0x3f011300 clkreq 0x0 ah8timer 0x0 pre-start
...
KEBAB UFS: NOP_PRE ringing slot 0
KEBAB UFS: NOP_WR doorbell write returned, DBR 0x1
```

  Below that line the console still printed
  `[Di]sabling local signing due to allow3rdParty = false`. The framebuffer
  console and other CPUs are therefore alive; this is not a whole-NoC
  deadlock, and the CPU polling the UFS MMIO may be the only wedged context.
  The photo is `wifi_drop/1798038507788912471367213371119.jpg`. The stale
  task-management base was therefore not the blocker, and neither was the
  `0x18` AH8 timer (it already read zero).

The kernel now has boot-arg switches for the remaining variables:
`kebabsmmu` (default off; `1` re-installs the kernel's bypass mapping over
UFSDxe's HALIOMMU state), `kebabclkreq` (default off; `1` restores the CFG2 and
clk_req writes) and `kebabnonop` (`1` skips the NOP-first command and sends the
TUR directly with the production descriptor). Two images are built from
`kerneltest14`'s kernel and left unflashed:

* `analysis/kerneltest15-smmuoff-f468cffd-boot.img` — SMMU mapping off,
  NOP-first; tests whether preserving UFSDxe's HALIOMMU mapping fixes the fetch.
* `analysis/kerneltest16-smmuoff-tur-da17b5f7-boot.img` — SMMU mapping off,
TUR-first; tests the working 8T driver's command order.

The 2026-12-24 follow-up below superseded this: `kerneltest15` was skipped
because `KebabUfsClockDxe` already writes the bypass mapping, `kerneltest16`
remains unflashed, and the first TUR+I experiment still wedged with DBR 0x1.
A black screen with `TzDxeLA`/`PILDxe` plus the vendor `UFSDxe` remains a
closed direction unless new firmware evidence changes the dependency picture.


## 2026-12-24 — Experiment A/B high results: TUR+I still wedges; native SMMU streams detached; diagnostic framebuffer-map panic

### Experiment A

Image `analysis/expA-tur-bit24-84e62e74-boot.img` (SHA-256
`84e62e7487d43cb9277f4e9d5c1a355429cb3028a952ac8a74844631c7504e1a`) used the
existing kernel `45ada596...` and firmware FD `9cee0e4d...`, with boot args
`kebabsmmu=0 kebabclkreq=0 kebab224mode=2 kebab225mode=2`. The final-screen photo
is `wifi_drop/17981236766546824430739674749958.jpg` (SHA-256
`85ca770571e385f311b09c16bc010c55af8a05dcaf5ea40a076492f913d703ec`).

The photo confirms:

- `HCE 0x1`, `HCS 0x10f`, `DBR 0x0`, `TDBR 0x0` before takeover.
- `install UTRLBA 0x206f30000 UTMRBA 0x206f33000` and matching readback.
- A TUR descriptor with `DW0 0x11000000`: `MARK_225_MODE 2 DW0 0x10000000`,
  `MARK_224_MODE 2 DW0 0x11000000`, `225 req=2 act=2 DW0 0x11000000`.
- After the doorbell, all of `MARK_WR`, `MARK_DBR read DBR 0x1`,
  `MARK_B read IS 0x0`, `MARK_C barrier done, DBR 0x1 IS 0x0`, and
  `smmu fault scr0 0x2d0406 gfsr 0x0 syn0 0x0 syn1 0x0` returned.
- The wedge happened **after** `MARK_C`, inside the
  `while (ufs_rd(REG_UTRLDBR) & 1)` polling loop
  (`10063-kebab-bringup.patch:783-795`), with no timeout; the last console line
  is `[Di]sabling local signing due to allow3rdParty = false`.
- There is no `MARK_224_TUR_RETURN`.

Hypothesis #5 (NOP-first or UTRD bit-24 I) is therefore excluded. The UFS
polling context still wedges on the first command.

### Experiment B high

Image `analysis/expB-fwdump-high-b5cd8ebc-boot.img` (SHA-256
`b5cd8ebc0bc7856693d734a57e2731d605a9d641e60f7639a3ca5eaedcdda9bc`) used
dump-only firmware FD `1540999748f6717d32fc432e95ba65d25859f687179dc327d0ae62642032feed`
and diagnostic kernel `5ecf4bac1ee3fd2ca06204e9e83c3dabac405c3eacd3738b1a9b89bd5106224c`,
with boot args `kebabsmmu=0 kebabclkreq=0 kebabwatch=1`.

The kernel's pre-takeover dump (photo
`wifi_drop/17981238503648922021813281595110.jpg`, SHA-256
`f89c918603db47ef0209e41fd14f1f20ebc71d85c8db3845590aea16ab98b20b`) says:

- UFSDxe-native `UTRLBA 0x9a12f000`, `UTRLBAU 0x00000000`, `UTMRLBA 0x9a130000`,
  `UTMRLBAU 0x00000000`, `UTRLRSR 0x1`, `UTMRLRSR 0x0`; `HCE 0x1`, `HCS 0x10f`.
- SMMU `scr0 0x2d0406` (`CLIENTPD=0`, `GFRE=1`, `GFIE=1`, **`USFCFG=1`**, so
  unidentified streams fault rather than bypass), `IDR0 0x4c017e57`,
  `IDR1 0x6000004a`, `IDR2 0x5111`, `gfsr 0x0`, `gsyn0 0x0`, `gsyn1 0x0`.
- No valid SMR matches `0x0e0` or `0x4e0` (`KEBAB UFS: smmu no match sid 0x0e0`
  and `sid 0x4e0`): UFSDxe left the UFS stream entries detached.

The kernel then installed its own `UTRLBA 0x206f30000` / `UTMRLBA 0x206f33000`,
reported `HCS 0x10f` with DP/UTRLRDY/UTMRRDY/UICRDY set, and reached
`KEBAB WATCH: NOP built UTRL 0x0000000206f30000 UCD 0x0000000206f31000` and
`KEBAB WATCH: smmu banks 0/0 0/0 pages 128`. It next panicked before any
observer thread started. The second photo
(`wifi_drop/17981238213361459056645202364321.jpg`, SHA-256
`ba595e69ca134a33ae530aef44babe4915ab663a3f483eefce914fbed9d493be`) shows the
panic: `kmem_alloc(..., 16777216, ...): failed with 3`. The
16,777,216-byte request matches the 16 MiB `ml_io_map(kebab_fb_pa, 0x1000000)`
in `kebab_watch_fb_init()`.

Consequently the Ring, Watch-SMMU and Watch-UFS bar states and doorbell/DBR
observations were **not reached**; there was no watcher data from B high.
Experiment B low was not run. The two photos do not show the firmware
`[KUFSNATIVE]` lines; the kernel pre-takeover reads above are the available
native-state record.

The native SMMU streams are detached. Experiment C therefore reuses the
dump-only firmware FD `1540999748f6717d32fc432e95ba65d25859f687179dc327d0ae62642032feed`
with `kebabsmmu=1`, so UFSDxe's PHY/link state stays untouched while the kernel
installs valid bypass mappings. Its diagnostic kernel (SHA-256
`57833ba046e02d334474e7639d427bdc384f8894bac5deaeb1d68c3433dd4a74`) carries
four changes: the boot-framebuffer mapping
(`kebab_kva_on ? phystokv(kebab_fb_pa) : kebab_fb_pa`, no 16 MiB `ml_io_map`),
`TLBIALLNSNH=0x68`/`TLBGSYNC=0x70`/`TLBGSTATUS=0x74` with the duplicate
post-takeover map call removed, `CB_FAR_HI` at context-bank `0x64`, and a 3 s
main heartbeat.

The prepared, unflashed Experiment C images are:

* `analysis/expC-dumpfw-smmu1-high-9c94b4e6-boot.img` (SHA-256
  `9c94b4e6a683d1c754777cb265b27ce89d2dd6306e8a579226e0df2aff8b536b`), boot args
  `... kebabsmmu=1 kebabclkreq=0 kebabwatch=1`; primary test.
* `analysis/expC-dumpfw-smmu1-low-2d420371-boot.img` (SHA-256
  `2d42037114f31dd3960431ea2c562a80f78eb9a9b4eb3406ff7ed03b5ad0b5f7`), same
  plus `kebablowwin=1`; fallback `< 4 GiB` control.

Both images embed FD `15409997...`, confirmed by extracting the firmware volume
after decompressing the boot kernel (the low image's `boot.json` also records
it). The old `analysis/expB-fwdump-low-256dba11-boot.img` is **DO NOT FLASH**:
it carries the panicking 5ecf4bac... kernel.

## 2026-12-25 — upstream sync (no device rebuild)

- The local `UniXNU` fork merged upstream `ccd2dc1` (GopFramebuffer `c24022f`;
  the macOS CursorPlane/swap-queue/mode-block update, macOS CI/security changes
  and arm64e patch promotions) and is at `df9d72e`. `uefi-kebab` merged
  upstream Mu-Silicium `afbb34f` and is at `236f272`.
- The iPadOS 17 kebab device configuration is unchanged. The
  `unixnu-bootimg-dtb.patch` still applies to upstream `ccd2dc1`
  (`bootimg.py` is unchanged); the local Linux fork already carries it.
- The saved Experiment C images (`9c94b4e6...` high and `2d420371...` low) were
  built before this sync with local framework `46537e3`, kernel `57833ba0` and
  firmware FD `15409997...`; they were not rebuilt by the sync. Experiment B
  low remains DO NOT FLASH.
