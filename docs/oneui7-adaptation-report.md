# One UI 7 (BYH7) S24 adaptation feasibility report

> Analysis date: 2026-08-21
> Material: `devices_ports/chc_oneui7_byh7_boot.img` (China S24, One UI 7 / Android 15)
> Conclusion up front: **feasible, but requires a complete recalibration**. The kernel is also 6.1 GKI, so the vulnerability applies; the build number differs greatly, so all symbol offsets need to be re-extracted.
> **Note: part of the kernel symbol extraction, offset comparison and feasibility analysis in this report was produced with AI assistance, and is provided for technical research and reference only.**

---

## 1. Kernel information

| Item | One UI 7 (BYH7) | Current One UI 8.5 (DZF2) |
|---|---|---|
| Kernel version | **6.1.99**-android14-11-2370239 | 6.1.145-android14-11-3254743 |
| Build number | **2370239** | 3254743 |
| Model identifier | abS9210ZCU4BYH7 | abS9280ZCS6DZF2 |
| Build time | 2025-08-20 | 2026-06-11 |
| Platform | e3q (S24 series) | e3q (S24 series) |
| Compiler | clang 17.0.2 | clang 17.0.2 |
| KIMAGE_TEXT_BASE | 0xffffffc008000000 | 0xffffffc008000000 |

**Conclusion**: same 6.1 GKI + same e3q platform + same compiler → **the CVE-2026-43499 exploit chain very likely applies**.

---

## 2. Symbol offset comparison (18 extracted)

| Symbol | DZF2 offset | BYH7 offset | Delta |
|---|---|---|---|
| call_usermodehelper_exec_work | 0x000d39cc | 0x000d58f4 | +0x1f28 |
| noop_llseek | 0x003a14e4 | 0x0039e594 | -0x7f50 |
| configfs_read_iter | 0x004712a4 | 0x0046d6e0 | -0x3bc4 |
| configfs_bin_write_iter | 0x004717d4 | 0x0046dc10 | -0x3bc4 |
| ashmem_ioctl | 0x00d3a314 | 0x00cd5a68 | -0x648ac |
| compat_ashmem_ioctl | 0x00d3ac4c | 0x00cd6350 | -0x648fc |
| ashmem_mmap | 0x00d3aca4 | 0x00cd63a8 | -0x648fc |
| ashmem_open | 0x00d3aed0 | 0x00cd65d4 | -0x648fc |
| ashmem_release | 0x00d3af58 | 0x00cd665c | -0x648fc |
| ashmem_show_fdinfo | 0x00d3b078 | 0x00cd677c | -0x648fc |
| anon_pipe_buf_ops | 0x01219d90 | 0x011a4490 | -0x75900 |
| ashmem_fops | 0x013d1140 | 0x0134bc98 | -0x854a8 |
| kmalloc_caches | 0x0176cbb8 | 0x016bad78 | -0xb1e40 |
| system_unbound_wq | 0x0223ae60 | 0x0214ae60 | -0xf0000 |
| nfulnl_logger | 0x016a61b8 | 0x02152a18 | +0x14ac860 |
| init_task | 0x0224f8c0 | 0x0215f040 | -0xf0880 |
| root_task_group | 0x0244cd80 | 0x0234bd80 | -0x100000 |
| sysctl_bootid | 0x026046e8 | 0x024c2628 | -0x1420c0 |

> Note: the `nfulnl_logger` delta is unusually large (+0x14ac860) and needs re-checking — it may be a different symbol with the same name (.data section vs .rodata).

**Conclusion**: every offset differs (deltas from -0x1420c0 to +0x14ac860); **the DZF2 target.h cannot be reused, and each symbol must be recalibrated individually**.

---

## 3. Special symbols still to be located (require disassembly signature matching)

The following symbols do not exist in the vmlinux symbol table (not exported / hidden); back when DZF2 was done, they were also located via memory signatures / disassembly:

| target.h macro | Description | Location difficulty |
|---|---|---|
| SELINUX_ENFORCING_OFF | `selinux_enforcing` global variable | Medium (search for references to selinux-related strings) |
| COPY_SPLICE_READ_OFF | anonymous pipe read callback | Medium (near the pipe code) |
| SLIDE_NFULNL_LOGGER_OFF | Needs re-checking (extracted, anomalous delta) | Low |
| SLIDE_LOGGERS_0_1_OFF | nf_loggers array | Medium |
| SLIDE_RANDOM_BOOT_ID_DATA_OFF | random boot id data | Medium |
| SLIDE_TRACEFS_WORKER_CALLER_OFF | tracefs worker call site | High (needs precise location) |
| P0_ORACLE series (probe target image, etc.) | physical memory oracle | High |

---

## 4. Feasibility assessment

### Optimistic factors ✓
1. **Vulnerability applies**: 6.1 GKI + e3q platform + same compiler, the CVE-2026-43499 chain is intact
2. **18 core symbols already extracted**: 70%+ of the target.h offsets
3. **Proven method**: DZF2 has already been completed end to end once, so the process carries over completely
4. **Fingerprint table can be generated**: p0_fingerprint is extracted from the kernel Image, and an existing script covers it

### Risk factors ⚠
1. **Locating the special symbols is a lot of work**: selinux_enforcing, copy_splice_read and 5-7 others need disassembly signature matching, which may take hours to days
2. **KASLR fingerprints must be regenerated**: the 32-row × 8-qword fingerprint table must be re-extracted from the BYH7 kernel
3. **Structure layouts may have changed**: 6.1.99 vs 6.1.145, offsets such as task_struct/pipe_buffer may differ
4. **No on-device verification**: the device on hand is DZF2 (rev 6) and **cannot be downgraded to flash One UI 7**; a One UI 7 device is needed for real testing
5. **The risk cannot be ignored**: even with all calibration done, getting it to work on a real device remains uncertain (probabilistic exploit)

---

## 5. Suggested roadmap

```
阶段 A（已完成）：提取内核 → 恢复 vmlinux → 提取 18 个符号偏移
阶段 B（进行中）：反汇编定位 5-7 个特殊符号 → 生成 BYH7 target.h
阶段 C：重生成 p0_fingerprint 指纹表 → 编译 payload
阶段 D：静态验证（偏移合理性检查）
阶段 E（需真机）：One UI 7 设备实测 → 逐阶段日志验证
```

**Current blocker**: locating the special symbols in stage B + a real device for stage E (a One UI 7 device must be obtained separately, or wait for a user with One UI 7 firmware to provide material).

---

## 6. Material inventory

```
/home/nt/root_research/devices_ports/
├── chc_oneui7_byh7_boot.img        # One UI 7 boot 分区 (100MB)
└── unpacked/
    ├── kernel                      # 提取的内核 Image (36.9MB)
    └── vmlinux_byh7.elf            # 恢复符号的 ELF (41.8MB) ← 定标核心资产
```

**Next steps needed**:
1. (Optional) A One UI 7 physical device or more One UI 7 firmware material
2. Decide whether to invest in locating the special symbols for stage B

---

> Back to [Documentation hub](README.md) · [Root README](../README.md)
