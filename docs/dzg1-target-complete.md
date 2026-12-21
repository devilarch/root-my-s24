# DZG1 adaptation calibration completion report

> Calibration date: 2026-08-21
> Target: `src/targets/e3q-S9280ZCS6DZG1/` (China S9280, One UI 8.5, kernel 6.1.145-android14-11-3254743-abS9280ZCS6DZG1)
> Source: `devices_ports/chc_oneui8.5_dzg1_boot.img` (originally misnamed `tgy_`, actually a China CSC)

## 1. Background

- The tester's device is a **Hong Kong** `S9280ZHS6DZG1` (build 33419968), but the boot sent to us was actually the **China** `S9280ZCS6DZG1` (build 3254743)
- The China DZG1 build number **3254743 is the same as DZF2**, so the function symbols are completely identical
- The data-section content, however, is slightly shifted (3.43% byte difference), so the content-type symbols need separate validation

## 2. Verification conclusion: comparison with DZF2

| Category | Symbol/macro | DZF2 | DZG1 | Match |
|---|---|---|---|---|
| Function | call_usermodehelper_exec_work | 0x0d39cc | 0x0d39cc | ✅ |
| Function | ashmem_ioctl/mmap/open/release/show_fdinfo | 0xd3a314 etc. | same | ✅ |
| Function | configfs_read_iter / bin_write_iter | 0x4712a4 / 0x4717d4 | same | ✅ |
| Function | generic_file_splice_read / noop_llseek | 0x3ef340 / 0x3a14e4 | same | ✅ |
| Data | anon_pipe_buf_ops | 0x1219d90 | 0x1219d90 | ✅ |
| Data | ashmem_fops | 0x13d1140 | 0x13d1140 | ✅ |
| Data | kmalloc_caches | 0x176cbb8 | 0x176cbb8 | ✅ |
| Data | nfulnl_logger (object) | 0x2242a20 | 0x2242a20 | ✅ |
| Data | random_table / boot_id slot | 0x23761e8 / +0x108 | same | ✅ |
| Data | sysctl_bootid | 0x26046e8 | 0x26046e8 | ✅ |
| Data | init_task / root_task_group | 0x224f8c0 / 0x244cd80 | same | ✅ |
| Data | selinux_state (enforcing@0) | 0x2521588 | 0x2521588 | ✅ |
| Config | TRACEFS_EVENT_ID | 106 | 106 | ✅ |
| Config | worker_thread caller | 0xdb1a0 | 0xdb1a0 | ✅ |
| **Content** | **nfulnl_logger.name string** | **0x16a65c5** | **0x16a6547** | ❌ **-0x7e** |

## 3. Key correction

**`SLIDE_NFULNL_LOGGER_OFF=0x16a61b8` in DZF2's target.h is a misaligned value copied from S928U1**
(DZF2's real name is at 0x16a65c5; the boot_id path failure was previously masked by the tracefs fallback)

DZG1's nfulnl_logger.name is actually at **`0x16a6547`**, which has been written into target.h as a DZG1-specific value.

## 4. Deliverables

```text
src/targets/e3q-S9280ZCS6DZG1/
├── target.h            # DZF2 基线 + DZG1 修正（label/指纹/logger 偏移）
└── p0_fingerprint.h    # 32 行 × 8 qword 指纹（DZG1 内核 @ 0x1f0000，脚本自验证通过）
build/e3q-S9280ZCS6DZG1/cve-2026-43499-app.stable.so  # 104128 B
```

Fingerprint generation:
```bash
perl generate_p0_fingerprint.pl devices_ports/dzg1_unpacked/kernel 0x1f0000 \
  src/targets/e3q-S9280ZCS6DZG1/p0_fingerprint.h   # verified 32 rows and 256 source qwords
```

## 5. Hardware verification (pending)

- Target: a China S9280ZCS6DZG1 device
- Expectation: after the boot_id leak path fix, the success rate should be higher than the DZF2 payload (DZF2 payloads previously failed intermittently on DZG1)
- Note: the Hong Kong S9280ZHS6DZG1 (build 33419968) symbols are unknown and its kernel must be extracted and calibrated separately

---

> Back to [documentation hub](README.md) · [root README](../README.md)
