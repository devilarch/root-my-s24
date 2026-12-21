# SM-S928B Europe S24 Ultra (e3q) AXK5 / BYD9 / CZA1 three-generation firmware batch calibration report

> Calibration date: 2026-10-24
> Status: **automatic calibration complete, all three payloads compile, awaiting hardware verification** (shipped since v3.5.2-beta.205, `tested=false`; visible only after enabling "untested payloads" in settings)
> Target: `fusion-s24u` → `src/targets/{e3q-S928BXXU4AXK5, e3q-S928BXXU4BYD9, e3q-S928BXXS4CZA1}/`
> Source material: `/home/nt/下载/s24uboot.img` (RAR5, containing three generations of boot) → renamed and archived as
>   `devices_ports/eur_oneui6.1_axk5_boot.img`, `eur_oneui7.0_byd9_boot.img`, `eur_oneui8.0_cza1_boot.img`
>   (all with Samsung signature `SM-S928B_EUR_XX_QKEY2`)
> Trigger: community reports that the existing S9280/Hong Kong payloads fail on Europe S928B devices; S928B and S9280 are **different models**,
>   so even the same build number does not allow sharing a payload. This round fills in the Europe S24U One UI 6.1 / 7.0 / 8.0 generations all at once.

---

## 1. Kernel information

| Item | AXK5 | BYD9 | CZA1 (Europe) |
|---|---|---|---|
| System | One UI 6.1 / Android 14 | One UI 7.0 / Android 15 | One UI 8.0 / Android 16 |
| Kernel version | `6.1.75-android14-11-29543898-abS928BXXU4AXK5` | `6.1.99-android14-11-30958380-abS928BXXU4BYD9` | `6.1.128-android14-11-31999054-abS928BXXS4CZA1` |
| Build number | **29543898** | **30958380** | **31999054** |
| Build time | 2024-11-08 | 2025-04-14 | — |
| boot sha256 | `fa61e531…73bad8` | `67af36ff…9d41cc` | `eec1c9d2…725dd8` |
| raw ARM64 Image | 35,904,000 B | 36,952,576 B | 36,956,672 B |
| Recovered ELF | `vmlinux_axk5.elf` (40,676,597 B, 97,796 symbols) | `vmlinux_byd9.elf` (41,854,579 B, 100,386 symbols) | `vmlinux_cza1_eur.elf` (41,880,408 B, 100,747 symbols) |
| Template | CHC CZA1 (6.1.128) | CHC CZA1 (6.1.128) | TGY CZA1 (6.1.128, same build number) |

**Key point**: the Europe CZA1 and Hong Kong CZA1 share the same build number (31999054), but their **`SLIDE_NFULNL_LOGGER_OFF` differs by 8 bytes**
(Europe `0x0160b70d` vs Hong Kong `0x0160b705`) — they are different models (S928B vs S9280) with different `.rodata` layouts.
**The same build number does not mean the same model**, which is the direct reason every target had to be re-run individually this round.

## 2. Calibration method (fully automated)

This round adds a general calibrator, `fusion-s24u/tools/calibrate_target.py`, which automates phases 1/2 of `ADAPTATION_GUIDE.md`:

1. **Symbol identity migration**: a template `target.h`'s `*_OFF` → `KIMAGE_TEXT_BASE + value` hits a template ELF symbol name
   → the new address of that symbol name in the target ELF. Across kernel generations this cannot reuse a wrong offset; renamed symbols have candidate fallbacks
   (`ashmem_miscs` is actually `ashmem_misc` on AXK5/BYD9).
2. **Image measurements** (6 items): `ashmem_misc(s)+0x10` (readback == `ashmem_fops`), `random_table+0x108`
   (readback == `sysctl_bootid`), `worker_thread+0xA0`, the unique string `nfnetlink_log\0`,
   tracefs event id = `(__event_sched_blocked_reason - __start_ftrace_events)/8 + 20`.
3. **BTF verification**: slice `__start_BTF` out of the kernel and measure 48 struct field offsets and struct sizes individually,
   turning "struct constants follow the template" from experience into a measured conclusion.
4. Generate `target.h` + `p0_fingerprint.h`, emit an audit TSV + Markdown report; exit non-zero on anomalies.

**Result: all three targets have 20 symbol migrations / 6 image-derived values / 112 carried over (48 of them BTF-measured) / 0 unresolved.**

## 3. Key offsets

| Macro | AXK5 | BYD9 | CZA1 (Europe) |
|---|---|---|---|
| `KMALLOC_CACHES_OFF` | 0x00160e158 | 0x0016ba938 | 0x0016c08f8 |
| `INIT_TASK_OFF` | 0x00206efc0 | 0x00215f040 | 0x00215f8c0 |
| `SYSTEM_UNBOUND_WQ_OFF` | 0x00205ae68 | 0x00214ae60 | 0x00214ae60 |
| `SLIDE_NFULNL_LOGGER_OFF` | 0x01560aa4 | 0x01605b1e | **0x0160b70d** |
| `SLIDE_TRACEFS_EVENT_ID` | 106 | 106 | 106 |
| `MM_STRUCT_SZ` | 0x3c0 | 0x3c0 | 0x3c0 |

`SLIDE_TRACEFS_EVENT_ID` comes out as 106 for all three generations independently (index 86 + 20), matching the Hong Kong build.
`MM_STRUCT_SZ` follows the template's `0x3c0`: BTF measurements on six 6.1 kernels (including 6.1.75/99/128/145/162) all give
`sizeof(mm_struct)` = `0x3c0`; the DZE2/EZIF payloads writing `0x400` is a historical tuning difference (both succeeded on a CZA1 device).

## 4. Build verification

```bash
cd 02_exploit工程/fusion-s24u
ANDROID_NDK_HOME=/home/nt/项目/samsung_root_research/06_工具链/android-ndk-r29 \
  make TARGET=e3q-S928BXXU4AXK5 stable all   # 其余两个同理
```

| Payload | Size | sha256 |
|---|---|---|
| `cve-2026-43499-S928BXXU4AXK5` | 104,128 B | `b346f8378b1b9fd6…` |
| `cve-2026-43499-S928BXXU4BYD9` | 104,128 B | `f03dd8f25fb75592…` |
| `cve-2026-43499-S928BXXS4CZA1` | 104,128 B | `0a81f47e138df4af…` |

- All three hit the 104,128 B size constraint; **a rebuild is byte-for-byte reproducible** (sha256 unchanged)
- 30 offsets spot-checked independently (target ELF `llvm-nm` address − `KIMAGE_TEXT_BASE` against `target.h`), all consistent
- root daemon reuses the shared asset `cve-2026-43499-root` (27,496 B, sha256 `d2dccd05…`, byte-identical to EZIF)

## 5. App integration

| Entry | Payload asset | System | Driver |
|---|---|---|---|
| `S928BCZA1` | `cve-2026-43499-S928BXXS4CZA1` | One UI 8.0 | `ksud-selected` |
| `S928BBYD9` | `cve-2026-43499-S928BXXU4BYD9` | One UI 7.0 | `ksud-selected` |
| `S928BAXK5` | `cve-2026-43499-S928BXXU4AXK5` | One UI 6.1 | `ksud-selected` |

- All three entries are `tested=false` (visible only after enabling "untested payloads" in settings)
- The group follows the Europe precedent "Hong Kong/Taiwan (overseas)" (same as EZIF and the SM-F966B Europe Z Fold7)
- **No dedicated driver was built**: all three are e3q / 6.1 KMI and reuse the generic `ksud-selected`;
  at runtime ksud replaces the module vermagic with the kernel vermagic (log `Replaced module vermagic with kernel-required value`),
  so a per-generation dedicated driver is not strictly required. If the driver fails to load on a device, build a dedicated one via the DDK route as done for EZIF.
- The entry range strings carry a build code (`"CZA1（欧版）"`, etc.) so that `coversBuild()` can parse the 4-character build code for range checks

## 6. Verification checklist

- [x] Symbol calibration (nm identity migration + item-by-item review)
- [x] p0 fingerprint generation (readback 256/256)
- [x] Formal target build (all 104,128 B, rebuild reproducible)
- [x] BTF struct verification (48 items)
- [x] App entry + payload assets wired in, `compileDebugKotlin` passes
- [ ] **Hardware verification** (recommended to collect `getprop ro.build.fingerprint`,
  `cat /sys/kernel/tracing/events/sched/sched_blocked_reason/id`, following the `ADAPTATION_GUIDE_FULL.md` §8 procedure)
- [ ] KernelSU dedicated driver (if needed, via the EZIF `adapt-ksu.sh` route)

## 7. Notes

- `BUILD_FINGERPRINT` is still a placeholder string (`samsung/e3qoxm/e3q:<n>/CP2A.XXXXXXXX.XXX/<PDA>:user/release-keys`):
  metadata only, not used by any artifact logic; fill it in once the device's `getprop ro.build.fingerprint` is available
- AXK5 (6.1.75) is the oldest 6.1 generation this App supports and predates several GKI patches;
  for device failures, suspect upstream behaviour changes (pipe / `call_usermodehelper`) first, not the offsets
- Analysis details are in the research repository's `devices_ports/s928b_{axk5,byd9,cza1_eur}_analysis.md`

## 8. Hardware feedback and fix (2026-10-25)

**Feedback**: a Europe user measured that **A14 (AXK5) and A15 (BYD9) both fail**; A16 (CZA1) was not tested.
The logs show KASLR slide is fine (`slide-kaslr-ok source=tracefs base=ffffffc0080c0000 slide=0xc0000`),
but the physrw stage always fails:

```
[-] KernelSnitch mm_struct leak failed
[-] prepare_kernel_page did not find usable nonzero source pointers
[!] pipe KernelSnitch sk_buff page leak failed   ← 之后 29 次全部如此
```

**Root cause: a wrong `MM_STRUCT_SZ` value.**

It is not the BTF `sizeof(mm_struct)` (which is `0x3c0` for every 6.1 kernel) but the KernelSnitch bruteforce
**step size** (`mm_struct_candidate += MM_STRUCT_SZ`) and the denominator for the slab object count
(`objs_per_slab = ORDER3_SIZE / MM_STRUCT_SZ`). A step of `0x3c0` **jumps over the real mm_struct**,
so the leak is guaranteed to fail; the `pipe` path uses the same step, so it fails the same way.

The three targets carried over `0x3c0` from the CZA1 template's `APP_S928_STABLE_RACE` branch (the template comment says
both 0x3c0 / 0x400 have worked, and the value was "merged back" at the user's request to align with some historical built-in payload in the App mainline);
whereas **the EZIF that has been verified on the same SM-S928B model** uses **`0x400`** on that branch, and all verified
6.1 targets (DZF2 / DZE2 / DZH3 / F741N…) use `0x400`.

**Fix**: `MM_STRUCT_SZ 0x3c0 → 0x400` in the stable branch of the three targets; rebuilds are all 104,128 B:

| target | sha256 prefix |
|---|---|
| AXK5 | `af781e89…` |
| BYD9 | `8fc8b56a…` |
| CZA1 (Europe) | `c1f07506…` |

> **Lesson**: the automatic calibrator only does symbol migration and BTF verification, so it **cannot judge this kind of "tuning constant"**.
> When generating a new target from another template, always check separately whether the
> `MM_STRUCT_SZ` / `SLIDE_WAITER_CORE` / `P0_KERNEL_PHYS_LOAD` in the `APP_S928_STABLE_RACE` conditional block match a target
> that has been **verified on the same model** (for this model: EZIF is the closest reference).
