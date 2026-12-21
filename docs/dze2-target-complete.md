# Hong Kong DZE2 adaptation calibration completion report

> Calibration date: 2026-08-22
> Target: `src/targets/e3q-S9280ZHS6DZE2/` (Hong Kong S9280, One UI 8.5, kernel 6.1.145)
> Source material: `devices_ports/tgy_oneui8.5_dze2_boot.img` (TGY Hong Kong CSC)

---

## 1. Kernel information

| Item | Hong Kong DZE2 | China DZF2 (reference) | United States S928U1 DZF2 |
|---|---|---|---|
| Build number | **33419968** | 3254743 | **33419968** |
| Model identifier | abS9280ZHS6DZE2 | abS9280ZCS6DZF2 | abS928USQS6DZF2 |
| Kernel version | 6.1.145-android14-11 | same | same |
| Compiler | clang 17.0.2 | same | same |
| KIMAGE_TEXT_BASE | 0xffffffc008000000 | same | same |

**Key conclusion**: the Hong Kong DZE2 build number **33419968 is the same as the United States S928U1** (not the China DZF2 build 3254743), so the symbol layout is closer to S928U1.

---

## 2. Calibration results

### 2.1 Symbol offset comparison (all 20 nm-resolvable symbols extracted)

| Symbol | DZE2 offset | DZF2 China | Match |
|---|---|---|---|
| call_usermodehelper_exec_work | 0x000d39cc | 0x000d39cc | = |
| noop_llseek | 0x003a14e4 | 0x003a14e4 | = |
| configfs_read_iter | 0x004712a4 | 0x004712a4 | = |
| configfs_bin_write_iter | 0x004717d4 | 0x004717d4 | = |
| generic_file_splice_read | 0x003ef340 | 0x003ef340 | = |
| ashmem_ioctl | 0x00d3a314 | 0x00d3a314 | = |
| compat_ashmem_ioctl | 0x00d3ac4c | 0x00d3ac4c | = |
| ashmem_mmap | 0x00d3aca4 | 0x00d3aca4 | = |
| ashmem_open | 0x00d3aed0 | 0x00d3aed0 | = |
| ashmem_release | 0x00d3af58 | 0x00d3af58 | = |
| ashmem_show_fdinfo | 0x00d3b078 | 0x00d3b078 | = |
| anon_pipe_buf_ops | 0x01219d90 | 0x01219d90 | = |
| ashmem_fops | 0x013d1140 | 0x013d1140 | = |
| **kmalloc_caches** | **0x0176c6f8** | **0x0176cbb8** | **!= (=S928U1)** |
| system_unbound_wq | 0x0223ae60 | 0x0223ae60 | = |
| nfulnl_logger | 0x02242a20 | 0x02242a20 | = |
| init_task | 0x0224f8c0 | 0x0224f8c0 | = |
| root_task_group | 0x0244cd80 | 0x0244cd80 | = |
| selinux_state | 0x02521588 | 0x02521588 | = |
| sysctl_bootid | 0x026046e8 | 0x026046e8 | = |

**Conclusion: 19/20 match the China DZF2; the only difference is `kmalloc_caches` (0x176c6f8 = the United States S928U1 value).**

### 2.2 Content-level symbol validation

| Symbol | Value | Validation method | Result |
|---|---|---|---|
| `SLIDE_NFULNL_LOGGER` | 0x016a61e6 | the `"nfnetlink_log"` string that `nfulnl_logger.name` points to | OK (0x2e away from DZF2's 0x16a61b8; this is the semantic value measured on DZE2) |
| `SLIDE_RANDOM_BOOT_ID_DATA` | 0x023762f0 | content == `&sysctl_bootid` | OK |
| `SLIDE_TRACEFS_EVENT_ID` | 106 | relative position inside the `__event_sched_blocked_reason` section | OK (same as DZF2) |
| `ASHMEM_MISC_FOPS` | 0x023bb5b0 | `ashmem_misc + 0x10` == `ashmem_fops` | OK (carried over from DZF2) |

### 2.3 Fingerprint table

`generate_p0_fingerprint.pl kernel 0x1f0000` generated 32 rows × 8 qwords; script readback check:

```text
verified 32 rows and 256 source qwords at probe 0x1f0000
```

The 8 qwords of Row0 (slide=0, probe 0x1f0000) match the raw kernel word for word.

---

## 3. Artifacts

```text
src/targets/e3q-S9280ZHS6DZE2/
├── target.h            # 25 个 *_OFF 宏 + 配置宏
└── p0_fingerprint.h    # 32 行 × 8 qword 指纹表
build/e3q-S9280ZHS6DZE2/
├── cve-2026-43499-app.stable.so  # 104128 B
└── cve-2026-43499-root           # 27072 B
```

Build command:

```bash
ANDROID_NDK_HOME=/home/nt/root_research/06_工具链/android-ndk-r29 \
  TARGET=e3q-S9280ZHS6DZE2 make stable
```

---

## 4. App integration

- The payload has been copied to `app/src/main/assets/cve-2026-43499-dze2`
- The `FirmwareVersion` enum gained `DZE2("cve-2026-43499-dze2", "One UI 8.5", "港版 DZE2")`
- Correction: the original DZF2 entry range "DZE2 – DZF2" was misleading — **the Hong Kong DZE2 `kmalloc_caches` differs from the China DZF2, so the DZF2 payload cannot be used**; it is now split into a separate entry

---

## 5. Hardware verification results

| Item | Result |
|---|---|
| Test device model | Hong Kong SM-S9280 (S9280ZHS6DZE2) |
| Verification date | 2026-08-22 |
| Result | **Success** (temporary root obtained, KernelSU loads normally) |

---

## 6. Risks and follow-up

| Item | Notes |
|---|---|
| Hardware verification | ✅ Done, succeeded on a Hong Kong device |
| Struct differences | Build number matches S928U1, so the task_struct/pipe_buffer layout should match S928U1; low risk (verified) |
| Probabilistic nature | The exploit itself is probabilistic; failures/reboots are normal |
| `SLIDE_NFULNL_LOGGER` | DZF2 copied the S928U1 value (0x16a61b8) and still succeeded despite the drift; DZE2 uses the measured semantic value 0x16a61e6, which is more precise |

---

> Back to [documentation hub](README.md) · [root README](../README.md)
