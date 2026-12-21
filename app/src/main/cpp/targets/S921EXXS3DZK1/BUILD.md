# SM-S921E DZK1 (e1q) 98260 target build

Standard procedure:

- Firmware: `S921EXXS3DZK1` (INS/OXM, One UI 9.0 / Android 17, security patch 2026-11-05)
- Kernel: `6.1.162-android14-11-34343818-abS921EXXS3DZK1`, built **2026-11-18 07:28:06 UTC**
- Source: AP package `boot.img.lz4` → `boot.img` (header v4) → raw Image 38,140,416 B
  kernel Image sha256 `51eb41928a15d473fe7bc540677760acfd92dcd98b854426ed9a0c277538928d`
- `vmlinux-to-elf`: 103,783 symbols, base `0xffffffc008000000`
- **Symbol recovery check**: `anon_pipe_buf_ops` static `0xffffffc00922ad50`, while the real-device run.log shows
  `ops=0xffffffc0093fad6c` → slide `0x1d001c`, exactly matching that run.log's `slide=0x1d001c`.
- BTF: parsed directly from the Image (118,232 types). `pipe_inode_info.bufs 0xa8`,
  `pipe_buffer` 0x28, `task_struct.cred 0x838`, `cred.uid 0x4` / `securebits 0x24`,
  `k_itimer.it_signal 0x60`, `signal_struct.posix_cputimers 0x120` —— all completely identical to EZIF.

## Differences from EZIF

The `.data` symbols and every structure layout are identical; only four `.text` addresses moved, all by **+0x1c**:

| Constant | EZIF (old) | DZK1 | Change |
|---|---|---|---|
| `STATIC_TIMER_SITE` | `…08193940` | `…0819395c` | +0x1c |
| `CRED_SITE_STATIC`  | `…080e5308` | `…080e5324` | +0x1c |
| `UMH_EXEC_WORK_STATIC` | `…080d3be0` | `…080d3bfc` | +0x1c |
| `TASK_SITE_STATIC`  | `…080ac27c` | `…080ac27c` | unchanged |

It follows the same pattern as the EZK1 record ("three call sites +0x1c"), but **DZK1 was rebuilt on 11-18 while EZK1 was built on 11-09**;
they are not the same kernel build and their payloads are not interchangeable.

## Why the old payload caused a reboot

The old 6.1.162 payload had `CRED_SITE_STATIC` written as `prepare_creds+0x4` (the function prologue),
instead of the return address of `kmem_cache_alloc`. The timer site is discovered **dynamically**, so a wrong constant does not fail on the spot:
`g_slide = site0 - STATIC_TIMER_SITE` silently yields a bogus slide (`0x1c0018`, whereas the real one is `0x1d001c`),
and every derived address after that is wrong. run.log evidence: `[credscan] site_low=0xb5324` — exactly the value of the **wrong constant** + slide
(it should be `0xb5340`). The bogus slide then writes garbage into the fake `pipe_buffer`'s `->ops`,
and the next pipe operation panics at `pipe_inode_info+0xa8`.

A guard has been added: after computing the slide, `run_plant()` verifies that it is 64KB-aligned, and if not it reports
`bad site … wrong offsets for this build` and exits, so a bogus slide no longer reaches kernel writes.

## Build

```bash
aarch64-linux-android34-clang -O2 -static -pthread -s -Wl,--build-id=none \
  -DRMS_PHYS_SCAN=0 -o libtimer timer_samtimer.c
```

- `libtimer`: 463,448 B, sha256 `3faf1ef8f9daaa91501a8da4ce0994e8640d4f5daf0253086a7279f25d473252`
- Status: the exploit chain has been run on a real device up to UMH injection and ksud execution; KSU late-load did not succeed (see below)

## Real-device conclusion (SM-S921E / DZK1)

**Success.** The full chain has been verified on a real device, with the final `kernelsu 233472 0 - Live 0x0000000000000000 (O)`
appearing in `/proc/modules` and `su -c id` returning `uid=0 root context=u:r:ksu:s0`.

Passed items: UAF `reaped=1`, cred write, fake `anon_pipe_buf_ops`, pipe read/write primitive,
`pipe->bufs` bootstrap, `wq/pwq/pool` chain, UMH injection (`uhexec` executing as `u:r:kernel:s0` uid=0).

Key conclusion: **the driver must be 3.3.1 KDP.**

- 3.2.5: `ksud late-load` returns 0, but the embedded ko's vermagic does not match
  `6.1.162-android14-11-34343818-abS921EXXS3DZK1`, so the module is not loaded.
- 3.3.1: uses user-space `init_module`, and when vermagic does not match it takes the target value from the kernel log, rewrites it and retries;
  measured loading succeeded.

## Two false failures when reading the log (important)

1. The `after: module=$(grep -c kernelsu /proc/modules)` at the end of `umh_action-stock.sh`
   prints `module=` as 0 —— this is a **timing** problem: grep runs at the same instant `late-load` returns,
   before the module has registered. Looking at `/proc/modules` a few minutes later shows `kernelsu`.
   Do not conclude failure from this.

2. `UMHPIPE_MISSING` is not necessarily a failure either: the sentinel file can be missing even when injection has already taken effect.
   Rely on `KernelSU: ...` in `dmesg` and on `/proc/modules`.

## Do not enable RMS_PHYS_SCAN

- `KERNEL_PHYS_LOAD = 0xa8000000` has been verified on a real device (`[+] umh wq=0xffffff8001cfb800` reads back a valid pointer).
- On DZK1 the scan loop hangs in `pipe_read` (no timeout when a candidate page is unreadable); measured, it hung for
  ten minutes with no output after `pipe->bufs`. The app does not compile that scan by default, keeping `-DRMS_PHYS_SCAN=0`.
- The device is a Snapdragon (SM8650), yet `0xa8000000` is still correct —— consistent with the e1q measurements in
  `docs/port-e1q-S9210ZCS6DZI1.md`.

## Fragility of the marker page verification

The number of `pipe user pfn` candidates differs on every boot (the successful runs had `recs=4/5`, the failed one `recs=6`).
The more candidate pages there are, the more likely the marker verification reads 0 on one of the first few candidates and fails (`marker pfn verify failed`).
This is a robustness problem in the payload, not a DZK1 calibration problem; rebooting yields a different set of candidates.

## Other

- Structure layouts come from BTF and are trustworthy; `.text` addresses come from kallsyms and have been cross-validated with the slide
  (`anon_pipe_buf_ops` static value + slide exactly matches the real device's `ops=`).
- Soft reboot (`ksud soft-reboot`) returns non-zero when no KSU module is installed, which is normal; no need to retry.
