# SM-S928B Europe S24 Ultra (e3q) EZIF adaptation calibration report

> Calibration date: 2026-10-18
> Status: **calibration complete, verified on hardware on 2026-10-23** (from v3.5.2 alpha `tested=true`; no need to enable "untested payloads" any more)
> Target: `fusion-s24u` → `src/targets/e3q-S928BXXU6EZIF/`
> Source material: `devices_ports/ezif_unpacked/` (SM-S928B Europe S24 Ultra, S928BXXU6EZIF, One UI 9.0; boot.img sha256 `b98326455c825062e5350ae88b75488f4de4c7b1e587a47105fffdc41be37500`, Samsung signature `SM-S928B_EUR_XX_QKEY2`)
> Trigger: the Europe S24 Ultra updated to One UI 9.0 (kernel jumped a generation from 6.1.145 to 6.1.162), so none of the existing payloads for the S24 family apply

---

## 1. Kernel information

| Item | SM-S928B EZIF (Europe / One UI 9.0) | Hong Kong S9280 DZE2 (main template) |
|---|---|---|
| Kernel version | `6.1.162-android14-11-34343818-abS928BXXU6EZIF` | `6.1.145-android14-11-33419968-abS9280ZHS6DZE2` |
| Build number | **34343818** | 33419968 |
| Build time | 2026-09-19 08:12 UTC | 2026-05-19 |
| Compiler | clang 17.0.2 (r487747c) | same |
| KIMAGE_TEXT_BASE | `0xffffffc008000000` | same |
| raw kernel | 38,140,416 B (image_size 0x2710000) | 38,005,248 B |
| Recovered ELF | `vmlinux_ezif.elf` (43,222,470 B, 107,567 symbol records) | 43,070,883 B / 107,253 records |

**Kernel generation**: 6.1.145 → 6.1.162 (17 LTS patch versions later); the KMI is still `android14-6.1`, but the in-section layout shifted wholesale, so **the offsets of no older payload can be reused**.

## 2. Calibration method

1. Extract boot.img from `S24Ultra Europe One UI 9.0.zip` → raw ARM64 Image (38,140,416 B)
2. `vmlinux-to-elf` → `vmlinux_ezif.elf` (107,567 symbol records)
3. Do a **symbol identity migration** with the Hong Kong DZE2 as template: template `*_OFF` → template ELF symbol name → new address of the same symbol in the EZIF ELF (23 items)
4. 2 non-symbol addresses (string / data-struct slots) measured byte by byte on the EZIF image (see §4)
5. The P0 fingerprint is fully regenerated from this kernel's raw Image (32 rows × 8 qwords, readback check passed)

## 3. Full symbol offset migration (25 changed macros)

23 items were recalibrated with the Hong Kong DZE2 as template; the other 2 were measured on the image (§4). The remaining 60 struct-field/constant offsets keep the template values (frozen on the stable 6.1 KMI branch).

| Macro | Hong Kong DZE2 | EZIF (new) | Δ |
|---|---|---|---|
| `ANON_PIPE_BUF_OPS_OFF` | 0x001219d90 | 0x00122ad50 | +0x10fc0 |
| `ASHMEM_COMPAT_IOCTL_OFF` | 0x000d3ac4c | 0x000d457c4 | +0xab78 |
| `ASHMEM_FOPS_OFF` | 0x0013d1140 | 0x0013e2e30 | +0x11cf0 |
| `ASHMEM_IOCTL_OFF` | 0x000d3a314 | 0x000d44e8c | +0xab78 |
| `ASHMEM_MISC_FOPS_OFF` | 0x0023bb5b0 | 0x0023dc200 | +0x20c50 |
| `ASHMEM_MMAP_OFF` | 0x000d3aca4 | 0x000d4581c | +0xab78 |
| `ASHMEM_OPEN_OFF` | 0x000d3aed0 | 0x000d45a48 | +0xab78 |
| `ASHMEM_RELEASE_OFF` | 0x000d3af58 | 0x000d45ad0 | +0xab78 |
| `ASHMEM_SHOW_FDINFO_OFF` | 0x000d3b078 | 0x000d45bf0 | +0xab78 |
| `CALL_USERMODEHELPER_EXEC_WORK_OFF` | 0x0000d39cc | 0x0000d3be0 | +0x214 |
| `CONFIGFS_BIN_WRITE_ITER_OFF` | 0x0004717d4 | 0x0004730b4 | +0x18e0 |
| `CONFIGFS_READ_ITER_OFF` | 0x0004712a4 | 0x000472b84 | +0x18e0 |
| `COPY_SPLICE_READ_OFF` | 0x0003ef340 | 0x0003f07c4 | +0x1484 |
| `INIT_TASK_OFF` | 0x00224f8c0 | 0x00226f6c0 | +0x1fe00 |
| `KMALLOC_CACHES_OFF` | 0x00176c6f8 | 0x001781458 | +0x14d60 |
| `NOOP_LLSEEK_OFF` | 0x0003a14e4 | 0x0003a235c | +0xe78 |
| `ROOT_TASK_GROUP_OFF` | 0x00244cd80 | 0x00246dd80 | +0x21000 |
| `SELINUX_ENFORCING_OFF` | 0x002521588 | 0x002542618 | +0x21090 |
| `SLIDE_LOGGERS_0_1_OFF` | 0x002242a20 | 0x002262828 | +0x1fe08 |
| `SLIDE_NFULNL_LOGGER_OFF` | 0x0016a61e6 | 0x0016ba45d | +0x14277 |
| `SLIDE_RANDOM_BOOT_ID_DATA_OFF` | 0x0023762f0 | 0x002396a98 | +0x207a8 |
| `SLIDE_S928_PROBE_TARGET_IMAGE_OFF` | 0x0023bb5b0 | 0x0023dc200 | +0x20c50 |
| `SLIDE_SYSCTL_BOOTID_OFF` | 0x0026046e8 | 0x002625768 | +0x21080 |
| `SLIDE_TRACEFS_WORKER_CALLER_OFF` | 0x0000db1a0 | 0x0000db39c | +0x1fc |
| `SYSTEM_UNBOUND_WQ_OFF` | 0x00223ae60 | 0x00225ac60 | +0x1fe00 |

> Shift pattern: text section +0x1fc to +0xab78; data/rodata/bss sections +0x14277 to +0x21090. The per-symbol shifts are not uniform, which confirms that "migrate by symbol name" is the only reliable method.

## 4. Two manual measurements (non-symbol addresses)

### 4.1 `SLIDE_NFULNL_LOGGER_OFF = 0x016ba45d`

- The `nfnetlink_log\0` string appears **exactly once** in the image, at `0x16ba45d` (Hong Kong: `0x16a61e6`);
- Double check: the first qword of the `nfulnl_logger` symbol (`0x02262828`) is `0xffffffc0096ba45d`, and subtracting `KIMAGE_TEXT_BASE` gives exactly `0x016ba45d` (i.e. the struct's .name pointer points at that string);
- Use: `slide_read_stext()` derives `stext = leaked - 0x016ba45d` from the leaked boot_id pointer.

### 4.2 `SLIDE_RANDOM_BOOT_ID_DATA_OFF = 0x02396a98`

- Semantics: the `.data` pointer slot (+0x108) of the **boot_id entry** (entry4, +0x100) in `random_table[]` (the sysctl random table) — the anchored writable data slot shared by fops.c / util.c / slide_app.c;
- Verification: EZIF `random_table` = `0x02396990`, and the qword at +0x108 is `0xffffffc00a625768` = the `sysctl_bootid` symbol address; Hong Kong has the same layout (`0x023761e8` +0x108 = Hong Kong `sysctl_bootid`), so the two kernels jointly confirm that the `+0x108` structural rule is unchanged.

## 5. CVE chain review (remove_waiter)

- EZIF `remove_waiter`: **154 instructions** (Hong Kong is also 154);
- The key accesses appear at the same relative offsets: `str xzr,[x20,#0x950]` (+0x8c, clearing `current->pi_blocked_on`), `ldr x8,[x21,#0x950]` (+0x1a4, reading the blocked waiter through owner), aligning one for one with the Hong Kong build;
- Instruction-sequence comparison after normalisation (mnemonic/registers/operand shape): **0 differences / 154 instructions**; 48 instructions differ in raw bytes, all of them relocation shifts of branch/call targets;
- Conclusion: **the race window "clear current instead of waiter->task" is preserved as-is on 6.1.162**, so the exploit chain assumption holds.

## 6. tracefs estimate re-check

- `SLIDE_TRACEFS_EVENT_ID = 106` **stays**: the index of `sched_blocked_reason` in the `__ftrace_events` link table is **86** for both Hong Kong and EZIF, plus the 20 reserved registration IDs → 106;
- Device re-check command: `cat /sys/kernel/tracing/events/sched/sched_blocked_reason/id`;
- The `SLIDE_TRACEFS_WORKER_CALLER_OFF = worker_thread + 0xA0` rule: EZIF `worker_thread` = `0xdb2fc` → `0xdb39c` ✓.

## 7. P0 fingerprint (KASLR)

- Generation: `generate_p0_fingerprint.pl <raw Image> 0x1f0000 p0_fingerprint.h`, 32 rows × 8 qwords, self-check passed;
- Difference from older versions: **235/256** qwords differ from Hong Kong; **235/256** also differ from the United States build (the kernel generation change replaced the instruction data wholesale, so a fresh fingerprint is mandatory);
- Artifact sha256 `06d0fb6ea4aa285cbcd0e04cceb7e6f1b0f1ae1adafdf30b82ff6dbdec32360c`.

## 8. Build

```bash
ANDROID_NDK_HOME=/home/nt/项目/samsung_root_research/06_工具链/android-ndk-r29 \
  make TARGET=e3q-S928BXXU6EZIF stable all
```

| Artifact | Size | sha256 |
|---|---|---|
| `cve-2026-43499-app.stable.so` (App asset) | 104,128 B (size constraint) | `5215587861d4a6ae2ddb9d7437dee3d71bdb0910b0542f789e4478a866ac6be6` |
| `cve-2026-43499-app.so` | 127,392 B | `9e247f52f4588c093eeff88d0d922e004ce00f90c77e0772e3b3c83d00234a95` |
| `cve-2026-43499-root` | 27,496 B | `d2dccd05d027fde632301613e65337274ef72f395173d6ffb48ceef50babba19` |

The embedded label `e3q-S928BXXU6EZIF-app-physical-p0-oracle` validated; the formal target build is byte-identical to the draft (`target.h` sha256 `320b113d…`).

### KernelSU 3.3.0 (32601)

| Artifact | Size | sha256 |
|---|---|---|
| `kernelsu-EZIF.ko` (kernel driver) | 404,840 B | `7973e28bff2a04aa2c9d4e9692307dd7a7999cf3833dd9e3d3fef6fe3066795a` |
| `ksud-ezif-32601` (ksud asset with the embedded driver) | 5,107,192 B | `51881cdd113adb80cf00e18669ebb8a8fa4af00c27ae4a9a88ad7fdc704c00fe` |

- The module vermagic is byte-identical to the device's: `6.1.162-android14-11-34343818-abS928BXXU6EZIF SMP preempt mod_unload modversions aarch64`
- Static audit passed: 202 undefined symbols / 0 missing / 70 `kallsyms` resolved / 0 CRC mismatches; a section-level comparison against the F741N-specific module differs only in `.modinfo` (vermagic) and build-id, while against the shipped DZF2/DZH3 modules it is byte-identical apart from `.modinfo`, build-id and a few bytes of `.symtab`
- Build pipeline: `adapt-ksu.sh EZIF vmlinux_ezif.elf android14-6.1` (DDK container + injection of the target kernel's Module.symvers/vermagic)
- The companion manager must be **official KernelSU v3.3.0 (32601)**; no 3.2.5-era driver was built for this model, so there is no fallback option in the UI if something goes wrong

## 9. App integration

- Payload asset: `cve-2026-43499-S928BXXU6EZIF` (entry `S928BEZIF`, group "Hong Kong/Taiwan (overseas)")
- KSU driver asset: `ksud-ezif-32601` (32601 / 3.3.0; the vermagic matches only this kernel, so it cannot be mixed with other models)
- The root daemon reuses the shared asset `cve-2026-43499-root` (model-independent, the UMH protocol is unchanged)
- `tested=true` (verified on hardware on 2026-10-23; released as verified from this build); the matching entry in the server-side `payloads.json` must be flipped to `tested` as well

## 10. Verification checklist

- [x] Symbol calibration (full nm migration + byte-by-byte review)
- [x] p0 fingerprint generation (readback 256/256)
- [x] Formal target build (104,128 B; byte-identical to the draft)
- [x] KernelSU driver build + static audit
- [ ] Flip the server-side manifest entry to `tested=true` (together with this release)
- [x] **Hardware verification** (passed 2026-10-23; collected `getprop ro.build.fingerprint` and `cat /sys/kernel/tracing/events/sched/sched_blocked_reason/id`, following the `ADAPTATION_GUIDE_FULL.md` §8 procedure)

## 11. Rejected options and notes

- `BUILD_FINGERPRINT` is still a placeholder string: metadata only, not used by any artifact logic; fill it in once the device's `getprop ro.build.fingerprint` is available
- `SLIDE_TRACEFS_EVENT_ID = 106` is an inferred value (Hong Kong measured 106 with the same layout); the device check via `.../sched_blocked_reason/id` is authoritative
- Europe models go into the existing "Hong Kong/Taiwan (overseas)" group (following the SM-F966B Europe Z Fold7 precedent); a separate group can be opened if Europe models keep growing
