# RootMyS24 v3.7.0

> **Stable release**. Compared with v3.6.4: new KernelSU 3.3.1 KDP driver, S24 FE (r12s) calibration,
> kernel build safety gate, reworked model page/settings page/log page, and tidied UI motion.

## Added

### KernelSU 3.3.1 KDP driver
- The driver versions gain a **3.3.1 KDP** entry: official KernelSU v3.3.1 + Samsung KDP/RKP/DEFEX compatibility patches, built by this repository's CI
- The LKM is built against android14-6.1, loaded from userspace by `ksuinit` with vermagic swapped at runtime,
  so DZJ3 (6.1.145-3254743) and One UI 9 (6.1.162-34343818) share the same ksud
- Companion manager: official KernelSU v3.3.1 (32680)
- Verified: on SM-S9280 / S9280ZHS6EZJ1 it loads successfully, `ksud 3.3.1 (uapi: 5)`, `su` works

### S24 FE (SM-S721B / r12s) 98260 calibration (experimental)
- Extracted kallsyms + BTF from the `boot.img` of `S721BXXUEEZIF` and compared struct layouts field by field against EZIF (identical)
- Recalibrated the symbol addresses and the three `kmem_cache_alloc` call sites; new target asset
  `samtimer/targets/S721BXXUEEZIF/libtimer`
- The physical base address is now **scanned at runtime** (`RMS_PHYS_SCAN`): on r12s `KERNEL_PHYS_LOAD + slide` does not hold,
  and in practice UAF/plant/marker passed while UMH read back garbage → scanning `wq→dfl_pwq→pool→worklist` determines the real base address
- The model page gains an **SM-S721B Europe S24 FE** entry (unverified; you must enable "untested payloads" in settings)

### Kernel build safety gate (fix for the EZK1 incident)
- Discovered that the build number in `uname -r` **does not uniquely identify a kernel**: EZIF (Sep 19) / EZJ1 (Oct 21) / EZK1 (Nov 9)
  are all `34343818`, but EZK1 is a rebuilt kernel, and 98260 on it reboots within 4 seconds
- 98260 entries gain interception:
  - a build code blacklist (`EZK1`)
  - a kernel build date blacklist (`2026-11-09`, parsed from `/proc/version` through the shell)
- The model page shows the kernel build date (e.g. `Kernel build 2026-10-21`), with a red warning and no recommendation when the blacklist matches

### Environment hiding
- Settings → Advanced and diagnostics → **Hide su compatibility mode**: turns `su_compat` off after root
- Cleaned up the leaked `/system/bin/logcat` mount left behind by older versions

### Model page
- The "current device (auto-detected)" card at the top: model · build number · kernel string · recommended engine/driver/verified status
- 98260 coverage is decided by **kernel build number** (EZIF/EZJ1/EZJB/EZJD and other userspace updates hit automatically)
- Entries sharing a payload are merged into a target row and expand when needed; selecting no longer returns to the home page automatically
- The settings page is split into "Common / Advanced and diagnostics"; the About page FAQ is collapsed by default

### Run log
- **History logs** became a toolbar-level button that opens a dedicated page (list + full-text dialog)
- **The log ID is generated as soon as a run starts**, so it can be copied halfway through; the ID now takes 8 digits of the RUN-ID trailing milliseconds (unique per run)
- When KSU is loaded and the driver is 3.3.x, a **soft reboot (load modules)** button floats at the bottom;
  fixed the button going dead because "UserService is not connected after an App restart" (it now rebinds on demand)

### Engineering
- nightly channel + `.github/workflows/nightly.yml` (daily automatic build, rolling pre-release)
- `docs/UI-GUIDELINES.md`: hard rules for corner radius/size/spacing
- KDP driver build pipeline (`.github/workflows/ksu-kdp.yml`, DDK image + reproducible build)
- UI motion tidy-up: Material 3 Expressive motion spec, breathing animations narrowed per state,
  hand-written frame loops following the system animation scale; the log page uses Wavy/Loading indicators
- Forum migrated to Discuz! X3.5 (server side; the App entry is unchanged and SSO login is automatic)

## Known limitations

- 3.3.1 KDP is an experimental driver: at worst a failed load panics/reboots; module activation depends on one zygote restart
- The S24 FE payload has not yet been verified successfully on a real device (being tracked on the alpha channel)
- **EZK1 (2026-11-09 kernel build) does not support 98260**: that kernel was rebuilt and rebooted in 4 seconds in testing; the App intercepts it
- 98260 can only run once per boot; if it fails, do a real reboot
- The soft reboot behind the manager button uses the official stop/start (framework restart, no kernel restart); the in-App button uses the patched path
- The 3.3.0 driver is still not recommended on 6.1.162 (the stock module occasionally causes a system_server crash loop)

## Verification

Artifacts are named `RootMyS24-v3.7.0-<code>-build<code>[-flavor].apk`, and `SHA256SUMS.txt` ships with the Release.
