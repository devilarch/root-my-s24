# United States S926U1 DZE2 (XAA) adaptation calibration report

> Calibration date: 2026-10-17
> Target: `fusion-s24u` → `src/targets/e2q-S926USQS6DZE2/`
> Source material: `devices_ports/xaa_oneui8.5_dze2_boot.img`
> (SM-S926U1, CSC XAA, S926U1UES6DZE2, boot sha256 `1d52c16449fcaeb9b00933b2a8ee1dc172d084a23212092d646ab96423c6c397`)
> Trigger: issue #10 — SM-S926U1 on DZE2 had 0 successes with the Hong Kong payload (9 cache gate failures + 2 trigger failures)
> Release status: **not included in v3.5.1** (calibration and static audit are done, but there is no S926U1 hardware verification yet; the firmware entry will be restored once verification passes)

---

## 1. Kernel information

| Item | United States S926U1 DZE2 | Hong Kong S9280 DZE2 (reference) |
|---|---|---|
| Build number | **33419968** | 33419968 |
| Model identifier | abS926USQS6DZE2 | abS9280ZHS6DZE2 |
| Kernel version | 6.1.145-android14-11 | same |
| Build time | Mon May 18 08:39:17 UTC 2026 | — |
| KIMAGE_TEXT_BASE | 0xffffffc008000000 | same |
| boot.img | 100,663,296 B | — |
| raw kernel | 38,005,248 B | same |

**Same build number as the Hong Kong DZE2** (33419968); a different batch from the China DZF2 (3254743).

## 2. Calibration method

1. `magiskboot unpack` → raw kernel (38,005,248 B)
2. `vmlinux-to-elf` → `vmlinux_dze2_xaa.elf` (43,070,883 B, 107,254 kallsyms records)
3. Full symbol comparison against the Hong Kong ELF: nm gives 107,253 lines each, with **103,479** symbols in common
4. Non-symbol constants (strings, pointer tables) re-checked byte by byte against the raw Image
5. The p0 fingerprint is regenerated from this kernel's raw Image (the script includes a readback check) and verified word for word against the ELF

## 3. Calibration conclusions

### 3.1 Full symbol comparison: only 7 of 103,479 common symbols differ

All the differences are in the `.rodata` string-constant area (a wholesale shift, related to the length of the model identifier string):

| Symbol | Hong Kong | United States | Difference |
|---|---|---|---|
| trunc_msg | 0x01678c08 | 0x01678bda | -0x2e |
| f_midi_shortname | 0x0167e6f7 | 0x0167e6c9 | -0x2e |
| max_tt_usecs | 0x016b6204 | 0x016b61d6 | -0x2e |
| f_midi_longname | 0x016c93dd | 0x016c93af | -0x2e |
| pty_line_name.ptychar | 0x016e4441 | 0x016e4413 | -0x2e |
| zero_mask | 0x01707c98 | 0x01707c6a | -0x2e |
| task_index_to_char.state_char | 0x01717c4a | 0x01717be0 | -0x6a |

Code-section/data-section symbol offsets and all struct layouts are identical (103,472/103,479 at exactly the same address).

### 3.2 The only offset that needs recalibration: SLIDE_NFULNL_LOGGER_OFF

The `"nfnetlink_log"` string is used as the marker for KASLR calibration (boot_id path) and for logging; it is a string constant that nm cannot cover, so it was measured from the raw Image bytes:

| | Offset |
|---|---|
| Hong Kong DZE2 (tgy) | `0x016a61e6` |
| **United States DZE2 (this target)** | **`0x016a61b8`** |
| United States DZF2 (e3q-S928USQS6DZF2) | `0x016a61b8` (identical) |

> How it was checked: in the United States ELF, `0x16a61b8` holds `nfnetlink_log\0` (the same address in the Hong Kong build holds an unrelated string; only `0x16a61e6` does), so the two kernels verify each other byte for byte.

### 3.3 p0 fingerprint: regenerated from the United States kernel

- 32 rows × 8 qwords; only **1 qword** differs from Hong Kong:
  - row `slide=0xa0000`, in-page offset `0x200`: Hong Kong `0x9106d0219000b001` → United States `0x9105e0219000b001` (corresponding to image `0x152200`, a difference in one instruction's immediate)
- Generation readback check 256/256; byte-by-byte verification against the ELF 256/256
- Embedded-in-binary verification: the new payload contains only the United States fingerprint words and no longer the Hong Kong ones (the shipped Hong Kong payload is the opposite)

### 3.4 Re-check of the other key values (all identical)

kmalloc_caches `0x176c6f8`, anon_pipe_buf_ops `0x1219d90`, the whole ashmem group (ioctl/mmap/open/release/show_fdinfo/fops/misc_fops), configfs read_iter/bin_write_iter, copy_splice_read `0x3ef340`, noop_llseek, call_usermodehelper_exec_work, system_unbound_wq, init_task, root_task_group, selinux_state, sysctl_bootid, nfulnl_logger(loggers) `0x2242a20`, boot_id pointer table `0x23762f0` (content = &sysctl_bootid ✓), ashmem misc table entry `0x23bb5b0` (content = &ashmem_fops ✓), tracefs caller `0xdb1a0` (byte-identical).

## 4. Build

```bash
ANDROID_NDK_HOME=/home/nt/项目/samsung_root_research/06_工具链/android-ndk-r29 \
  TARGET=e2q-S926USQS6DZE2 make stable
# → build/e2q-S926USQS6DZE2/cve-2026-43499-app.stable.so
#   104,128 B（尺寸约束）
#   sha256 549bd287a93cc4322e35678d7907a39cad82f6251ad8015ff6047bd7b139a2ba
```

App integration: asset `cve-2026-43499-dze2-xaa`, entry `S926U1DZE2` (overseas group, `tested=false` by default).

## 5. Relationship to the issue #10 symptoms

The shipped Hong Kong DZE2 payload was merged on 2026-08-22 11:20 (App commit cbc2a34), **before** that day's 20:09 pipe gate v2 and other fixes:

| Fix | Commit | Significance for S926U1 |
|---|---|---|
| cache gate 8 pages→64 pages + per-slot read + in-gate find_pipe_buffer | 3c3d09b (8/22 20:09) | all 9 gate failures in the log scanned only 8 pages with slab_cache=0 on every page |
| relax cache_match (any non-zero kmem_cache + strict validation) | 292cf7b (8/22 23:42) | in the successful samples pipe_buffer often lands in normal2k rather than cgroup2k |
| KernelSnitch futex_hashsize roundup alignment | a7038eb (8/23) | leak correctness when the online CPU count differs |
| CFI trigger timeout/retry, tracefs slide=0 defence, etc. | 7c8d3ea / ea0552c (8/23) | the 2 `triggered=0` cases in the log |
| root umh child-process exit timing (black-screen reboot fix) | b02e77e (8/24) | payload side, root-stage stability |

Key conclusions from the S926U1 log (465 lines; 11 full attempts + 2 aborted; 0 successes):

- KASLR resolution is **correct**: tracefs source, slide=0xe0000; the CFI readback misc_fops = `0xffffffc0094b1140`, matching `KIMAGE+slide+ASHMEM_FOPS_OFF` bit for bit
- The write primitive works (cfi write/read both ret=35)
- Failure point: no kmalloc-2k slab page at all within the 8-page window (slab_cache all 0); the same signature also appears about 1/3 of the time on Hong Kong devices — the 64-page scan + relaxed matching targets exactly this

## 6. Verification checklist

- [x] Symbol/offset calibration (nm 103,479 + byte-by-byte review)
- [x] p0 fingerprint generation (readback 256/256)
- [x] Build (104,128 B / sha256 recorded)
- [x] Fingerprint embedded-in-binary verification
- [ ] **Hardware verification** (issue #10 / SM-S926U1, pending)

## 7. Rejected options and notes

- `PIPE_DRAIN_SLABS` / `PIPE_RECLAIM_SLABS` stay at 10 (the agreed value for all targets; 16 would trip the pipe-user-pages-soft limit)
- The root helper (`cve-2026-43499-root`) reuses the App's current version (md5 `1a79f8b4…`, the version b399aa5 deliberately restored); this payload's UMH protocol is unchanged, so no replacement is needed
- If the United States S928U1 (e3q) upgrades to the DZE2 batch, its string-area layout will match this kernel and the payload should in theory apply as well — but that boot image was not obtained, so it is not written into the coverage; widen the entry description once a real case appears
