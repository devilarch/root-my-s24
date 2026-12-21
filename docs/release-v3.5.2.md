## This release: full support for the SM-S928B Europe S24 Ultra

The cumulative updates after v3.5.1 ship as **v3.5.2**. The core change turns **SM-S928B (Europe S24 Ultra, e3q)**
from "can only borrow the Hong Kong S9280 payload" into a **dedicated adaptation**:

- **One UI 9.0 (EZIF) moves to official support after real-device verification** (no longer requires enabling "untested payloads");
- all three generations of Europe payloads are added in one go —— **One UI 6.1 / 7.0 / 8.0** (`tested = false`, pending real-device verification).

> **Release channel note**: this version first went out as two prerelease increments, then merged into a third prerelease ——
> - `v3.5.2-beta.205`: includes the three new Europe payloads, EZIF not yet promoted
> - `v3.5.2-alpha.206`: EZIF promoted, but without the three new payloads
> - `v3.5.2-beta.208`: **the union of both**
> - `v3.5.2-beta.211`: fixes the real-device failure of the three Europe payloads (`MM_STRUCT_SZ`)
> - `v3.5.2-beta.219`: **currently recommended**, adds SM-S9210 Hong Kong CZD2 support on top of 211 (issue #20)
>
> The early prereleases are kept for reference; the following stable release will include everything at once.

---

## 1. SM-S928B Europe One UI 9.0 (EZIF) becomes verified

- Payload `cve-2026-43499-S928BXXU6EZIF` (One UI 9.0 / kernel `6.1.162-android14-11-34343818-abS928BXXU6EZIF`, build number 34343818)
- Dedicated KernelSU 3.3.0 (32601) driver `ksud-ezif-32601`
- **Verified on a real Europe device on 2026-10-23** → the entry sets `tested = true`:
  it no longer requires enabling "untested payloads" in settings to be visible, and the risk warning is no longer shown

## 2. Three new Europe payloads (AXK5 / BYD9 / CZA1, pending real-device verification)

| Payload asset | System | Kernel version | Build number |
|---|---|---|---|
| `cve-2026-43499-S928BXXU4AXK5` | One UI 6.1 / Android 14 | `6.1.75-android14-11-29543898` | 29543898 |
| `cve-2026-43499-S928BXXU4BYD9` | One UI 7.0 / Android 15 | `6.1.99-android14-11-30958380` | 30958380 |
| `cve-2026-43499-S928BXXS4CZA1` | One UI 8.0 / Android 16 | `6.1.128-android14-11-31999054` | 31999054 |

- All three are `e3q` platform, `EUR` CSC, Samsung signature `SM-S928B_EUR_XX_QKEY2`
- The driver reuses the generic 6.1 series `ksud-selected` (replaced automatically at runtime per kernel vermagic; no dedicated driver was built)
- **All three are `tested = false`**: they only show after enabling "untested payloads" in settings, and the page carries a risk warning
- ⚠ **Same build number ≠ same model**: Europe CZA1 and Hong Kong CZA1 share the build number `31999054`, but
  `SLIDE_NFULNL_LOGGER_OFF` differs by 8 bytes (Europe `0x0160b70d` vs Hong Kong `0x0160b705`),
  and the `.rodata` layout differs, so **the two payloads are not interchangeable**

For the calibration procedure see [`docs/s928b-eur-axk5-byd9-cza1-target-complete.md`](s928b-eur-axk5-byd9-cza1-target-complete.md):
fully automatic symbol identity migration + image verification + BTF cross-check; all three targets have **0 unresolved items** and pass the P0 fingerprint check.

## 3. Root flow improvements

- **KernelSU modules can be disabled before late-load**: the flow gains a "disable KSU modules first" step, with an explicit note that
  this action **does not restore automatically** and the modules must be re-enabled by hand
- **Fixed how the root helper is invoked**
- Step numbering corrected

## 4. Not included / pending verification (important)

- None of the **three Europe payloads above has real-device test feedback yet**, so they are not marked "verified". Once verification passes they will,
  as usual, be promoted to `tested = true`; if they fail, please attach `getprop ro.build.fingerprint` and a run log.
- The **United States S24+ (SM-S926U1 / XAA) DZE2 payload** is still not included (same as v3.5.1, it will go out after real-device verification).

## 5. Real-device feedback fix (`v3.5.2-beta.211`)

A Europe user found **A14 (AXK5) and A15 (BYD9) failing**, with A16 (CZA1) untested. The log showed a normal KASLR slide
(`slide-kaslr-ok source=tracefs slide=0xc0000`), but the physrw stage failed 100% of the time:

```
[-] KernelSnitch mm_struct leak failed
[-] prepare_kernel_page did not find usable nonzero source pointers
[!] pipe KernelSnitch sk_buff page leak failed
```

**Root cause**: `MM_STRUCT_SZ` is not the BTF `sizeof(mm_struct)` (`0x3c0` across all of 6.1), but rather KernelSnitch's
bruteforce **stride** (`mm_struct_candidate += MM_STRUCT_SZ`) and the slab object-count denominator
(`objs_per_slab = ORDER3_SIZE / MM_STRUCT_SZ`). With the stride written as `0x3c0`, it steps over the real mm_struct,
so the leak is guaranteed to fail. The three payloads inherited the value from an unverified template (CZA1), while **the EZIF verified on the same model**
and all other verified 6.1 payloads use `0x400`.

**Fix**: the three payloads were rebuilt with `MM_STRUCT_SZ → 0x400` (all 104,128 B) and take effect from this release on.
All three remain `tested = false` and will be promoted once confirmed on a real device.
See [`s928b-eur-axk5-byd9-cza1-target-complete.md`](s928b-eur-axk5-byd9-cza1-target-complete.md) §8 for details.

## System requirements

- Model: see "Supported devices" in the root README (S24 series, some S23/S25 models, Z Flip/Fold series and W23)
- System: Android 12 or above (Samsung One UI, see the support list for specific firmware)
- Authorization: Shizuku or direct wireless debugging
- Manager: KernelSU 3.3.0 (32601, recommended) or 3.2.5 (32525, fallback), chosen per model

## Known issues

- The three new Europe payloads are **untested**; real-device results are still being collected; a kernel panic is within the expected risk, so back up your data before trying
- BakaSU mode is experimental: the flow must be re-run on every boot, `selinux_hide` is unavailable, and **do not** tap
  "install/flash" inside the manager (it writes boot and risks bricking the device)
- Some third-party ported payloads (S23/S25/S26/foldable series and so on) are still marked "untested"
  and only show after enabling "untested payloads" in settings

## 6. New SM-S9210 Hong Kong CZD2 (`v3.5.2-beta.219`, issue #20)

Calibrated independently after a user provided the stock boot image:

- Payload `cve-2026-43499-S9210ZHS5CZD2` (104,128 B)
- Kernel `6.1.128-android14-11-31999054-abS9210ZHS5CZD2` (build number 31999054)
- Entry `S9210CZD2`: One UI 8.0 / Hong Kong Galaxy S24 / Hong Kong-Taiwan group, `tested = false`

**Same build number ≠ same platform**: its kernel build number is exactly the same as e3q's CZA1, but **e1q is Exynos 2400 while
e3q is Snapdragon 8 Gen 3**, and 25 of the 90 identically named offsets differ (a constant Δ+0x800 in the text area, Δ+0xa54 in the ashmem function area),
so **the payloads are not interchangeable**. The calibration template therefore uses the same-platform `e1q-S9210ZCU4BYH7`.

Calibration summary: 19 migrated / 6 image-derived / 114 reused (47 measured with BTF) / P0 fingerprint ok;
in addition `SELINUX_ENFORCING_OFF` was corrected by hand (BTF measures the `selinux_state.enforcing` offset as 0;
the unverified +1 in the template was wrong).
See `devices_ports/s9210_czd2_analysis.md` in the research repository.

## Artifact verification

| Version | APK | Size | SHA-256 |
|---|---|---|---|
| `v3.5.2-beta.219` | `RootMyS24-v3.5.2-beta.219.apk` | 50,691,463 B | `4da607f513152dbd7fc5605425ea9e6b9c16cf98a2e1861d8fb9adca30d48ecb` |
| `v3.5.2-beta.211` | `RootMyS24-v3.5.2-beta.211.apk` | 51,155,942 B | `235723d7c9a2247b74a3212981181821141b68f7da4629a4a3117b76fe9455c8` |
| `v3.5.2-beta.208` | `RootMyS24-v3.5.2-beta.208.apk` | 51,153,078 B | `3d5214c95a0e201a37ab95326253065cb4c9e4290d611421ce70879a3e477c73` |
| `v3.5.2-beta.205` | `RootMyS24-v3.5.2-beta.205.apk` | 51,222,070 B | `77d227dbbd7a7b6c9fd205ab42b50084ddb16140dbf2ad7884d664c1b0e6aa54` |
| `v3.5.2-alpha.206` | `RootMyS24-v3.5.2-alpha.206.apk` | 51,116,963 B | `1ab98cad3470dbb3ce332ce6f27e66e768132c816a7fec0d5c5f0493f402123b` |

- Download: <https://github.com/NanoTurtle1145/root-my-s24/releases>
- Both APKs are signed with the official keystore (certificate SHA-256
  `12daafaaa2beea11c6ec6c6353d4899331b0fbe15e17c20c887e0a4510ade9af`)
