# SM-S721B (Galaxy S24 FE) 98260 payload calibration

> Status: **static calibration complete, awaiting device verification** (issue #49). The payload has shipped on the alpha channel.

## Target

| Item | Value |
|---|---|
| Model | SM-S721B (Galaxy S24 FE, `r12s`, Exynos 2400e, OXM) |
| Firmware | `S721BXXUEEZIF` (One UI 9.0 / Android 17, security patch 2026-09-05) |
| Kernel | `6.1.162-android14-11` (**no** `-<build>-ab<suffix>` suffix), built 2026-09-19 |
| Payload | engine 98260 (posix-cpu-timers UAF); the CVE is only fixed in 6.1.191, so this kernel is still affected |

## Key conclusions

1. **The S24 payload does not apply**: the S24 kernel release is
   `6.1.162-android14-11-34343818-abS9280ZHS6EZJ1` while the FE is `6.1.162-android14-11`,
   a different kernel (earlier S721B attempts with the GhostLock payload all ended `failed@stage3`).
2. **Struct layouts are exactly the same as EZIF**: diffing the BTF of the two kernels field by field, the sizes and member offsets of
   `k_itimer / cred / task_struct / pipe_inode_info / pipe_buffer / work_struct /
   pool_workqueue / workqueue_struct / worker_pool / posix_cputimers / signal_struct /
   page / user_struct / ucounts / user_namespace` are **all identical**.
   So only the per-build **symbol addresses** and the 3 `kmem_cache_alloc` call sites need replacing.

## Calibration method (replayed and validated on EZIF)

1. `unpack_bootimg` to get `kernel` (ARM64 Image);
2. `vmlinux-to-elf` to recover symbols from kallsyms (r12s: 115,698 symbols, base `0xffffffc008000000`);
3. Locate BTF inside the kernel Image (magic `0x9feb`, `__start_BTF`/`__stop_BTF`) and parse the structs;
4. Disassemble and take the **return address** of each `kmem_cache_alloc*` call as the site:
   | Object | Function | call | site |
   |---|---|---|---|
   | `k_itimer` | `do_timer_create` | +0xa4 | **do_timer_create+0xa8 = `0xffffffc008194fe0`** |
   | `cred` | `prepare_creds` | +0x1c | **prepare_creds+0x20 = `0xffffffc0080e5e70`** |
   | `task_struct` | `dup_task_struct` | +0x50 | **dup_task_struct+0x54 = `0xffffffc0080acb7c`** |
5. The remaining symbols come straight from kallsyms (`selinux_state`, `panic_on_warn`, `kdp_enable`,
   `system_unbound_wq`, `call_usermodehelper_exec_work`, `anon_pipe_buf_ops`,
   `creds_fast_hash`, `root_user`, `init_user_ns`, `init_ucounts`, `init_groups`).

> Re-running the same scripts against the EZIF kernel yields `…193940 / …0e5308 / …0ac27c`,
> **exactly matching** the constants in the existing EZIF payload, which shows the method has no bias.

The full constant table is in `app/src/main/cpp/targets/S721BXXUEEZIF/offsets.h`.

## Artifacts

- `app/src/main/assets/samtimer/targets/S721BXXUEEZIF/libtimer`
  (static aarch64 ELF, NDK r29 / API 34, 2,337,456 B)
- reuses the shared `samtimer/uhexec`, `umh_action*.sh`, `ksud-32525`

## Verification checklist

- [ ] whether the alpha package can stage and run `libtimer umhpipe` on this model
- [ ] whether `KERNELSU_LIVE` and `su` behave normally
- [ ] need to confirm whether `CRED_ALLOC_KDP` (0xd0, the KDP-specific cred slab) matches this kernel
      — that value comes from EZIF experience; if it does not match, the KDP credential-install stage will print a failure
- [ ] on failure, capture the run-log ID and compare the stage output to locate which constant is off

## Device test records

### alpha.331 (2026-11-22, issue #49)

User-provided run log (local ID `99245289`):

- `[+] pid=... [base] made=512 best=0xffffff7eb8066000 count=31` → UAF triggers normally
- `[+] plant1 ... marker pfn verified=0x91d9f6` → physical plant / marker verification normal
- `[+] umh wq=0x9b3aee3c00000000` → **garbage read back**
- `[!] umh bad wq -- parking without reap`

Conclusion: the per-build symbol/site calibration is correct (UAF, slide, pipe, plant all pass); the fault is in the
**kernel image physical base**: the shared payload assumes `phys = KERNEL_PHYS_LOAD + slide + (sym - KERNEL_VA_BASE)`
(true for e3q), which does not hold on r12s.

Fix: add `-DRMS_PHYS_SCAN=1`, scan 2MB-aligned physical candidates at runtime, determine `g_kphys_base` by validating
`wq → dfl_pwq → pool → worklist`, and convert everything through
`static_phys()` / `runtime_phys()` afterwards.

### alpha.3

Awaiting device testing.

## 2026-12-19 recalibration (standard procedure)

- Re-ran the procedure with the `S721BXXUFEZJ6` boot.img from issue #51: `vmlinux-to-elf` yields 115,697 symbols; `do_timer_create`/`prepare_creds`/`dup_task_struct` plus the 3 `kmem_cache_alloc` sites and all static symbols are exactly the same as UEEZIF (the same r12s kernel)
- BTF field by field: `k_itimer.it_signal=0x60`, `signal_struct.posix_cputimers=0x120`, cred/task/pipe/workqueue are **the same** as EZIF → the earlier "OFF_KITIMER_IT_SIGNAL mismatch" conclusion does not hold; the `safe_unlink: bad it_signal 0` in the log is a non-fatal warning emitted while cleaning up the old V
- Found the real problem: the `RMS_PHYS_SCAN` scan was written as 2MB alignment + reading `LINEAR_MAP_BASE+p` (the wq variable actually lives at `.data` offset `delta=0x22eac58`, and the KASLR slide is 64KB-aligned), which made FE/EZK1 fail at the UMH stage; changed to a 64KB step, reading `base+delta`, and setting `g_kphys_base=base` on a hit
- New payload: 464,544 B, sha256 `07922da89ca6854b0a021143…`; shared by `S721BXXUEEZIF` and `S721BXXUFEZJ6`; untested, in all/exp
