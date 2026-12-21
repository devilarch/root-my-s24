# One UI 7 (BYH7) adaptation calibration completion report

> Calibration date: 2026-08-21
> Target: `src/targets/e1q-S9210ZCU4BYH7/` (China S24 e1q / S9210, One UI 7 / Android 15, kernel 6.1.99-android14-11-2370239)
> Preceding report: [`oneui7-adaptation-report.md`](oneui7-adaptation-report.md) (feasibility analysis, comparison of 18 symbol offsets)
> **Note: the symbol location, offset derivation and verification in this report were partly produced with AI-assisted analysis; they are for technical research and reference only.**

---

## 1. Completion status

| Phase | Content | Status |
|---|---|---|
| A | Extract kernel → recover vmlinux → extract symbol offsets | ✅ (preceding report) |
| B | Disassemble and locate special symbols → generate BYH7 `target.h` | ✅ done in this round |
| C | Regenerate `p0_fingerprint.h` → compile payload | ✅ done in this round |
| D | Static verification (symbol/content/fingerprint cross-checks) | ✅ done in this round |
| E | Hardware verification (requires a One UI 7 device) | ⏸ pending hardware (out of scope this round) |

Deliverables (`/home/nt/root_research/02_exploit工程/fusion-s24u/`):

```text
src/targets/e1q-S9210ZCU4BYH7/
├── target.h            # 全部 25 个 *_OFF 宏 + 配置宏（242 行）
└── p0_fingerprint.h    # 32 行 × 8 qword 指纹表（148 行）
build/e1q-S9210ZCU4BYH7/cve-2026-43499-app.stable.so  # 104128 B，ELF64 有效
```

Build command:

```bash
ANDROID_NDK_HOME=/home/nt/root_research/06_工具链/android-ndk-r29 \
  TARGET=e1q-S9210ZCU4BYH7 make stable
```

---

## 2. Special symbol location results (phase B)

The following symbols are not in the vmlinux symbol table, or need signature matching; each one was confirmed individually this round:

| target.h macro | BYH7 offset | Location method |
|---|---|---|
| `SLIDE_NFULNL_LOGGER_OFF` | `0x01605e7f` | the `"nfnetlink_log"` string that `nfulnl_logger.name` points to (qword0 of nm symbol 0x2152a18) |
| `SLIDE_LOGGERS_0_1_OFF` | `0x02152a18` | the `nfulnl_logger` struct (nm symbol) |
| `SLIDE_RANDOM_BOOT_ID_DATA_OFF` | `0x0227a2d0` | whole-image search for content == `&sysctl_bootid` (the `.data` pointer slot of the random_table boot_id entry) |
| `SLIDE_SYSCTL_BOOTID_OFF` | `0x024c2628` | `sysctl_bootid` (nm symbol) |
| `SLIDE_TRACEFS_WORKER_CALLER_OFF` | `0x000dd03c` | return address of `bl schedule` inside `worker_thread` (0xdd038) |
| `SELINUX_ENFORCING_OFF` | `0x02420440` | the `selinux_state` struct (.bss section, nm symbol) |
| `COPY_SPLICE_READ_OFF` | `0x003ec12c` | `generic_file_splice_read` (nm symbol) |
| `ASHMEM_MISC_FOPS_OFF` | `0x022beea8` | `ashmem_misc + offsetof(miscdevice, fops)=0x10`, content == `ashmem_fops` (verified) |
| `SLIDE_TRACEFS_EVENT_ID` | `106` | relative position of `__event_sched_blocked_reason` inside the ftrace-event section (0x10f6b8-0x10f408=0x2b0=86 entries + base 20) |

### 2.1 Corrections to the preceding report

The `nfulnl_logger 0x02152a18 large anomalous difference (+0x14ac860)` annotation in the preceding report needs correcting:

- `0x02152a18` **really is** the `nfulnl_logger` struct (confirmed by nm symbol, qword0 = name pointer → `"nfnetlink_log"` @ 0x1605e7f), it was not mislabelled.
- The preceding report mistakenly treated **DZF2 target.h's `SLIDE_NFULNL_LOGGER_OFF` (0x16a61b8)** as "the nfulnl_logger offset" and compared it with `0x02152a18`, arriving at the "abnormally large difference" conclusion.
- In reality DZF2's `SLIDE_NFULNL_LOGGER_OFF=0x16a61b8` is a value **copied from S928U1**: in S928U1 that address holds the `"nfnetlink_log"` string, but **DZF2's own `nfulnl_logger.name` actually points to `0x16a65c5`** (0x40d apart). That is, DZF2's boot_id leak offset carries an undetected deviation (masked by other slide paths such as tracefs/physical, so it does not affect the final success).
- BYH7 uses the **correct semantics**: `SLIDE_NFULNL_LOGGER_OFF = the string pointed to by nfulnl_logger.name = 0x01605e7f`.

---

## 3. Symbol offset summary (phase B final values)

| target.h macro | DZF2 | BYH7 | Difference |
|---|---|---|---|
| CALL_USERMODEHELPER_EXEC_WORK | 0x000d39cc | 0x000d58f4 | +0x1f28 |
| SLIDE_TRACEFS_WORKER_CALLER | 0x000db1a0 | 0x000dd03c | +0x1e9c |
| COPY_SPLICE_READ | 0x003ef340 | 0x003ec12c | -0x3214 |
| NOOP_LLSEEK | 0x003a14e4 | 0x0039e594 | -0x7f50 |
| CONFIGFS_READ_ITER | 0x004712a4 | 0x0046d6e0 | -0x3bc4 |
| CONFIGFS_BIN_WRITE_ITER | 0x004717d4 | 0x0046dc10 | -0x3bc4 |
| ASHMEM_IOCTL | 0x00d3a314 | 0x00cd5a68 | -0x648ac |
| ASHMEM_COMPAT_IOCTL | 0x00d3ac4c | 0x00cd6350 | -0x648fc |
| ASHMEM_MMAP | 0x00d3aca4 | 0x00cd63a8 | -0x648fc |
| ASHMEM_OPEN | 0x00d3aed0 | 0x00cd65d4 | -0x648fc |
| ASHMEM_RELEASE | 0x00d3af58 | 0x00cd665c | -0x648fc |
| ASHMEM_SHOW_FDINFO | 0x00d3b078 | 0x00cd677c | -0x648fc |
| ANON_PIPE_BUF_OPS | 0x01219d90 | 0x011a4490 | -0x75900 |
| ASHMEM_FOPS | 0x013d1140 | 0x0134bc98 | -0x854a8 |
| KMALLOC_CACHES | 0x0176cbb8 | 0x016bad78 | -0xb1e40 |
| SLIDE_NFULNL_LOGGER | 0x016a61b8* | 0x01605e7f | -0xac339 |
| SYSTEM_UNBOUND_WQ | 0x0223ae60 | 0x0214ae60 | -0xf0000 |
| SLIDE_LOGGERS_0_1 | 0x02242a20 | 0x02152a18 | -0xf0808 |
| INIT_TASK | 0x0224f8c0 | 0x0215f040 | -0xf0880 |
| ASHMEM_MISC_FOPS | 0x023bb5b0 | 0x022beea8 | -0xfc708 |
| ROOT_TASK_GROUP | 0x0244cd80 | 0x0234bd80 | -0x100000 |
| SLIDE_RANDOM_BOOT_ID_DATA | 0x023762f0 | 0x0227a2d0 | -0xfc620 |
| SELINUX_ENFORCING | 0x02521588 | 0x02420440 | -0x101148 |
| SLIDE_SYSCTL_BOOTID | 0x026046e8 | 0x024c2628 | -0x1420c0 |

\* The DZF2 value is the deviating value copied from S928U1 (see 2.1); BYH7 uses the correct semantic value.

---

## 4. Static verification results (phase D)

### 4.1 Symbol cross-validation (nm)

All 19 nm-resolvable symbols match (`llvm-nm vmlinux_byh7.elf`, offset = address - KIMAGE_TEXT_BASE):

```text
call_usermodehelper_exec_work 0xd58f4   noop_llseek 0x39e594   configfs_read_iter 0x46d6e0
configfs_bin_write_iter 0x46dc10        ashmem_ioctl 0xcd5a68  compat_ashmem_ioctl 0xcd6350
ashmem_mmap 0xcd63a8                    ashmem_open 0xcd65d4   ashmem_release 0xcd665c
ashmem_show_fdinfo 0xcd677c             anon_pipe_buf_ops 0x11a4490  ashmem_fops 0x134bc98
kmalloc_caches 0x16bad78                system_unbound_wq 0x214ae60  init_task 0x215f040
root_task_group 0x234bd80               sysctl_bootid 0x24c2628 selinux_state 0x2420440
generic_file_splice_read 0x3ec12c       nfulnl_logger 0x2152a18
```

### 4.2 Content-level verification

| Check | Result |
|---|---|
| `nfulnl_logger` qword0 == `&"nfnetlink_log"` @ 0x1605e7f | ✅ |
| `ashmem_misc+0x10` (fops field) == `ashmem_fops` @ 0x134bc98 | ✅ |
| content of the boot_id data slot (0x227a2d0) == `&sysctl_bootid` @ 0x24c2628 | ✅ |
| all 25 `*_OFF` macros within the valid range (.kernel 0x0-0x233da00 / .bss 0x233da00-0x333da00) | ✅ |

### 4.3 Fingerprint table verification

`generate_p0_fingerprint.pl kernel 0x1f0000` generated 32 rows × 8 qwords; the script runs its own readback check:

```text
verified 32 rows and 256 source qwords at probe 0x1f0000
```

The 8 qwords of Row0 (slide=0, probe 0x1f0000) match the raw kernel word for word.

### 4.4 TRACEFS_EVENT_ID derivation

```text
BYH7:  __event_sched_blocked_reason @ 0x10f6b8
       ftrace-event 段起始 @ 0x10f408 (第一个事件 __event_initcall_level)
       差值 0x2b0 = 86 个 8 字节条目 + Android 6.1 动态事件基址 20 = 事件 ID 106
DZF2:  __event_sched_blocked_reason @ 0x1ff560, 段起始 0x1ff2b0 → 同样 106
```

The relative in-section positions agree between the two kernels → `SLIDE_TRACEFS_EVENT_ID 106` stays.

---

## 5. Configuration kept unchanged (cannot be verified statically)

The following are heuristics/stability constants tuned for DZF2 and are **copied from DZF2 as-is** (they cannot be derived by static analysis and need on-device debugging):

- `SLIDE_S928_STABLE_RACE` block: `MM_STRUCT_SZ 0x400`, `SLIDE_WAITER_CORE 6`
- `SKB_DATA_DELTA (-0x1000)` / `SLIDE_S928_SKB_DATA_DELTA (-0xe80)`
- bank-related: `SLIDE_BANK_SLOTS 4`, `SLIDE_S928_BANK_LOCK_BASE 0x0ea0`, `SLIDE_S928_BANK_LOCK_SHIFT 10`, etc.
- `SLIDE_PSELECT_WORD_SHIFT 3`
- `SLIDE_P0_OFFSET_CANDIDATES` (32 of them, 0x000000..0x1f0000)
- `P0_ORACLE_*` slot constants (GATE_SLOT 0 / PROBE_SLOT 1 / etc.)

> ⚠ Struct layouts (task_struct / pipe_buffer / rt_mutex_waiter, etc.) may differ between 6.1.99 and 6.1.145; if the device cannot reach a given stage, check the BTF layout first (the `COMPACT_RT_MUTEX_WAITER`-related offsets).

---

## 6. Risks and follow-up

| Item | Notes |
|---|---|
| BUILD_FINGERPRINT | uses the inferred value `samsung/e1qzcx/e1q:15/AP3A.240905.015.A2/S9210ZCU4BYH7:user/release-keys` (taken from the device's `getprop ro.build.fingerprint`, platform e1q / S9210 China standard edition). The macro is only an identifier and is not referenced in the C sources |
| Hardware verification | phase E needs a One UI 7 device. The device is currently on DZF2 (rev 6) and cannot be downgraded to One UI 7 |
| Probabilistic nature | the exploit itself is probabilistic; the success rate accumulates with attempts, and failures may panic/reboot (normal) |
| Struct differences | if 6.1.99 vs 6.1.145 causes a stage to fail, locate it from the ADAPTATION_GUIDE stage logs and check the BTF |

---

> Back to [documentation hub](README.md) · [root README](../README.md)
