# Korea SM-F741N DZE1 (b6q) adaptation calibration report

> Calibration date: 2026-10-18
> Status: **verified on hardware** (beta.191 validated by a Korea user, issue #16; released as verified from v3.5.1)
> Target: `fusion-s24u` → `src/targets/b6q-F741NKSS4DZE1/`
> Source material: `devices_ports/f741n_unpacked/` (SM-F741N Korea Z Flip6, F741NKSS4DZE1, boot.img sha256 `0037d7ebd4f19cf858c471f22507947aa3087ac51d276f87700e87d2f86ce8c0`)
> Trigger: a Korea user asked for help — F741N previously had no matching payload or KernelSU driver

---

## 1. Kernel information

| Item | Korea F741N DZE1 | United States S926U1 DZE2 (reference) |
|---|---|---|
| Kernel version | `6.1.145-android14-11-33418572-abF741NKSS4DZE1` | `…-33419968-abS926USQS6DZE2` |
| Build number | **33418572** | 33419968 |
| Build time | 2026-05-15 05:58 UTC | 2026-05-18 08:39 UTC |
| Compiler | clang 17.0.2 (r487747c) | same |
| KIMAGE_TEXT_BASE | `0xffffffc008000000` | same |
| boot.img | 100,663,296 B | 100,663,296 B |
| raw kernel | 38,005,248 B | same |
| Recovered ELF | `vmlinux_f741n_dze1.elf` (43,070,883 B, 107,253 symbol records) | — |

**Same kernel branch as the United States DZE2** (same clang, same KIMAGE, build numbers 1396 apart), compiled 3–4 days earlier than the two DZE2 reference devices.

## 2. Calibration method

1. `magiskboot unpack` → raw kernel (38,005,248 B)
2. `vmlinux-to-elf` → `vmlinux_f741n_dze1.elf` (107,253 symbol records)
3. Full symbol comparison against the United States/Hong Kong ELFs: extract the whole `(name,type) → addr` table with `llvm-nm -n --defined-only` and align by `name+type` (103,520 keys)
4. Non-symbol constants (strings, pointer tables) re-checked byte by byte against the raw Image
5. The p0 fingerprint is regenerated from this kernel's raw Image (the script includes a readback check) and verified word for word against the ELF

## 3. Calibration conclusions

### 3.1 Full symbol comparison (vs United States DZE2): only 2 of 103,520 symbols differ

| Symbol | F741N | United States S926U1 | Difference |
|---|---|---|---|
| `task_index_to_char.state_char` | `0xffffffc009717c0e` | `0xffffffc009717be0` | +0x2e |
| `zero_mask` | `0xffffffc009707c98` | `0xffffffc009707c6a` | +0x2e |

Both are `.rodata` string constants used for printing; **the code section, data section, and every function and variable address are 100% identical**.

Compared with the Hong Kong build: 6 string-label differences (5 of 0x2e, 1 of 0x3c) — the known "United States ↔ Hong Kong whole-`.rodata`-string-area shift" pattern.

### 3.2 The only offset that needs checking: SLIDE_NFULNL_LOGGER_OFF

| Kernel | Offset of `"nfnetlink_log"` in the Image |
|---|---|
| **Korea F741N (this target)** | **`0x016a61b8`** |
| United States DZE2 (e2q-S926USQS6DZE2) | `0x016a61b8` (identical) |
| Hong Kong DZE2 (e3q-S9280ZHS6DZE2) | `0x016a61e6` |

> How it was checked: raw Image bytes plus the first qword pointer value of the `nfulnl_logger` struct, as a double check. F741N shares the address with the United States build, so the United States template can be reused unchanged; if the Hong Kong template were reused instead, the value must be changed to `0x016a61b8`.

### 3.3 p0 fingerprint: regenerated from the F741N kernel

- 32 rows × 8 qwords; **256/256 identical** to the Hong Kong fingerprint; **1 qword** different from the United States fingerprint:
  - row `slide=0xa0000`, second qword: Hong Kong/F741N `0x9106d0219000b001` → United States `0x9105e0219000b001`
- Generation readback check 256/256; regenerating with the same pipeline from the United States kernel yields bytes identical to the existing `e2q` fingerprint in the repository (pipeline credibility check)

### 3.4 Key anchors and CVE chain preconditions (checked item by item across the three kernels, all identical)

- Anchor symbols (relative to KIMAGE_TEXT_BASE): `call_usermodehelper_exec_work` `0xd39cc`, `anon_pipe_buf_ops` `0x1219d90`, `ashmem_fops` `0x13d1140`, `kmalloc_caches` `0x176c6f8`, `system_unbound_wq` `0x223ae60`, `nfulnl_logger` `0x2242a20`, `init_task` `0x224f8c0`, `root_task_group` `0x244cd80`, `selinux_state` `0x2521588`, `sysctl_bootid` `0x26046e8`
- `remove_waiter` (offset `0x0111fcb8`, 0x268 bytes) disassembles byte-identically; the race window "clear `current->pi_blocked_on` instead of `waiter->task->pi_blocked_on`" exists on F741N too (for the full path review see section 5 of the research repository's analysis report)

## 4. Build

```bash
ANDROID_NDK_HOME=/home/nt/项目/samsung_root_research/06_工具链/android-ndk-r29 \
  make TARGET=b6q-F741NKSS4DZE1 app stable
```

| Artifact | Size | sha256 |
|---|---|---|
| `cve-2026-43499-app.stable.so` (App asset) | 104,128 B (size constraint) | `cf0de020ee3bb1b3b9c16ced1ac5cc7193654087b199c9535d9e7a9cdd63e3ac` |
| `cve-2026-43499-app.so` | 127,392 B | `9cd2b36f8195816a41c3c6a181750a613e46eb5176403cc5173ffb230fad9513` |
| `cve-2026-43499-root` | 27,496 B | `d2dccd05d027fde632301613e65337274ef72f395173d6ffb48ceef50babba19` |

The embedded label `b6q-F741NKSS4DZE1-app-physical-p0-oracle` validated; byte-identical to the draft build.

### KernelSU 3.3.0 (32601)

| Artifact | Size | sha256 |
|---|---|---|
| `kernelsu-F741N.ko` (kernel driver) | 404,840 B | `e201114262160262e09134e6f972ee25601c5a819f428a5579eea75d18f05d3c` |
| `ksud-f741n-32601` (ksud asset with the embedded driver) | 5,107,192 B | `f8648635d401a72aa8687bd5d6db0b8e84c2fe01e5c251c228b2e4e6c3852a23` |

- The module vermagic is byte-identical to the device's: `6.1.145-android14-11-33418572-abF741NKSS4DZE1 SMP preempt mod_unload modversions aarch64`
- Static audit passed: 202 undefined symbols / 0 missing / 70 `kallsyms` resolved / 0 CRC mismatches; section-level comparison against the shipped DZF2 module is byte-identical apart from `.modinfo` (vermagic), build-id and a few bytes of `.symtab`
- The companion manager must be **official KernelSU v3.3.0 (32601)**; no 3.2.5-era driver was built for F741N, so there is no fallback option in the UI if something goes wrong

## 5. App integration

- Payload asset: `cve-2026-43499-F741NKSS4DZE1` (entry `F741NDZE1`, group "Korea")
- KSU driver asset: `ksud-f741n-32601` (32601 / 3.3.0; the vermagic matches only this kernel, so it cannot be mixed with other models)
- The root daemon reuses the shared asset `cve-2026-43499-root` (model-independent, the UMH protocol is unchanged)
- `tested=true` (since v3.5.1, beta.191 verified on hardware, issue #16); the `F741NDZE1` entry in the server-side `payloads.json` has been flipped to `tested=true` as well

## 6. Verification checklist

- [x] Symbol calibration (nm over 103,520 symbols + byte-by-byte review)
- [x] p0 fingerprint generation (readback 256/256)
- [x] Formal target build (104,128 B; byte-identical to the draft)
- [x] KernelSU driver build + static audit
- [x] Server-side manifest entry configuration (`tested=false`, minVc=186; `builds` narrowed to this model's three carrier builds so neighbouring models do not leak into the statistics)
- [x] **Hardware verification** (beta.191, confirmed by a Korea user in issue #16)

## 7. Rejected options and notes

- `PIPE_DRAIN_SLABS` / `PIPE_RECLAIM_SLABS` stay at 10 (the agreed value for all targets)
- `BUILD_FINGERPRINT` is still a placeholder string (`BP4A.XXXXXXXX.XXX`): metadata only, not used by any artifact logic; fill it in once the device's `getprop ro.build.fingerprint` is available
- This target is a direct reuse of the United States template (no `*_OFF` changed); the overall raw Image differences (F741N vs United States: 451,363 B / 15,911 ranges) do not affect the symbol address table — the parts the exploit calibration depends on are completely identical, and the remaining risk is concentrated in the on-device race success rate
