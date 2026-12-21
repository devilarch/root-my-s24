# S9280 unlock-free root research material index

> Compiled 2026-08-17. Organized by "research stage" for easy review.

## 1. Firmware and kernel (stage 1)

| File | Description |
|---|---|
| `s9280_port/boot_dzf2.img.lz4` | Raw boot partition image extracted from the AP firmware (22MB) |
| `s9280_port/boot_dzf2.img` | Decompressed boot image (100MB, can be unpacked with magiskboot unpack) |
| `s9280_port/kernel_dzf2_raw` | Decompressed kernel image (38MB, raw zImage bytes) |
| `s9280_port/vmlinux_dzf2.elf` | **Core asset**: ELF recovered by vmlinux-to-elf, containing all symbols (43MB) |
| `s9280_port/p0_fingerprint_dzf2.h` | KASLR slide fingerprint (32 rows × 8 qwords, device-verified 32/32) |

Firmware version: S9280ZCS6DZF2 (One UI 8.5, 2026-06), kernel `6.1.145-android14-11-3254743-abS9280ZCS6DZF2`.

## 2. Exploit project (stage 3)

| Path | Description |
|---|---|
| `s9280_port/fusion-s24u/` | exploit source project (the S24 version of the IonStack reference implementation) |
| `.../src/targets/e3q-S9280ZCS6DZF2/target.h` | **S9280 adaptation config** (corrected offsets/constants) |
| `.../build/e3q-S9280ZCS6DZF2/cve-2026-43499-app.stable.so` | Final payload (104128B, bundled in the app) |
| `.../build/e3q-S9280ZCS6DZF2/cve-2026-43499-root` | root helper (27072B, su_daemon) |
| `s9280_port/fusion_s24u.tar.gz` | Packed project backup |

## 3. On-device diagnostic tools (stage 4 troubleshooting)

| File | Description |
|---|---|
| `s9280_port/pipe_test.c` + binary | F_SETPIPE_SZ behavior diagnosis (quota/limit determination) |
| `s9280_port/ksu_test.c` + binary | KernelSU driver probe (reboot-magic syscall + ioctl) |
| `s9280_port/pipe_android61.c` | Android 6.1 kernel pipe.c source (for comparing against disassembly) |
| `s9280_port/last_kmsg_panic.log` | **Key crash log**: list_del BUG (evidence of the worklist race) |

## 4. Reference research (stage 0)

| Path | Description |
|---|---|
| `~/rootmygalaxy/Root-My-Galaxy/` | S25U unlock-free root reference project (app side) |
| `~/rootmygalaxy/Root-My-Galaxy-Payloads/` | Payload repository: PORTING.md, S928U1.md, per-model kdp modules |
| `.../kernelsu/` | KernelSU v3.2.5 per-model variants (e3q-S928U1-kdp etc.) |
| `~/rootmygalaxy/CyberMeowfia/` | IonStack source (vulnerability mechanics) |
| `~/rootmygalaxy/coolapk-s9280-solution/` | Coolapk tool (the community has success cases; its 16/16 failures at preparing-memory are more likely an environment issue — a leftover process polluting the pipe_bufs quota — rather than a wrong offset) |
| `~/root_research/*.md / *.json` | fusion_s24u.md, od4_* (odin4 analysis), rmgp_* (RMG issues) |

## 5. Toolchain (stages 1/3)

| Path | Description |
|---|---|
| `~/sam85/tools/` | samloader (firmware download), odin4 (Thor protocol flashing, including 4 local fixes), magiskboot, adb |
| `~/sam85/scripts/` | flash.sh / repack_kernel.sh / make_abl_only.sh etc. |
| `s9280_port/android-ndk-r29/` | NDK r29 (for building the payload / diagnostic tools) |
| `s9280_port/android-14/` | build-tools (apksigner) |
| `s9280_port/s9280.keystore` | Signing key (pass: s9280root) |

## 6. Release artifacts

| Path | Description |
|---|---|
| `~/AndroidStudioProjects/RootMyS9280/` | App project (v1.6, open sourced) |
| `s9280_port/modules/` | Zygisk-Next / LSPosed / KnoxPatch modules |
| `s9280_port/blog_images/` + `blog_s9280_root.md` | Blog post and figures |
| `s9280_port/KernelSU_v3.2.5_32525-release.apk` | KernelSU Manager (official) |

## 6.5. Run-log analysis and external experience (added 2026-08-22)

| File | Description |
|---|---|
| `run-log-analysis.md` | Line-by-line comparative analysis of **S9280 DZF2 success vs OneUI7 BYH7 failure** (including the struct page offset root-cause correction) |
| `sm-s9380-rmg-root-experience.md` | **Measured temporary-root experience on SM-S9380 China ZCSCCZG1** (Coolapk article archive): CVE-2026-43499 mechanics, the complete exploit chain, firmware profile porting offsets (STRUCT_PAGE_*), the boot quiet window 120s timing, Shell/App domain differences, the failure criteria for the two gates (P0/FOPS), and the stable parameter baseline |

> Current BYH7 failure root cause (corrected 2026-08-22): a wrong `struct page` field offset (the `cache08=fffffffe...` vmemmap address signature), so the four items such as `STRUCT_PAGE_SIZE=0x40` and `STRUCT_SLAB_CACHE_OFF=0x08` need checking against the 6.1.99 BTF; the out-of-range `object_index=28` is an occasional soft difference.

## 7. Key-conclusion memo

1. **S9280 and S928U1 kernel symbols agree on 16/17**, the only difference being `kmalloc_caches`: 0x176cbb8 (China) vs 0x176c6f8 (United States)
2. **F_SETPIPE_SZ EPERM is not a kernel restriction**: it is a leftover `cve43499-hold` process polluting uid 2000's pipe_bufs quota (which also explains the Coolapk tool's 16/16 failures at the preparing-memory stage — likewise an environment issue rather than a wrong offset; the community's success cases confirm this)
3. **The worklist race**: while injecting into the workqueue the display driver enqueues concurrently → orphan work → `__list_del_entry_valid` BUG on `cancel_work_sync` → panic (fixed by "re-check before injecting")
4. **How to tell KNOX is intact**: `ro.boot.warranty_bit=0` + `verifiedbootstate=green` (flashing official firmware does not trip it)
5. The ordinary GKI kernelsu.ko can be loaded on the China model (version 32525), with the kdp variant as a fallback

---

> Back to [documentation hub](README.md) · [root README](../README.md)
