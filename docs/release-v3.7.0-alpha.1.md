# RootMyS24 v3.7.0-alpha.1

> **alpha channel**: experimental build of the engine/framework, may be unstable. For daily use please wait for beta/stable.
> Focus this time: **new KernelSU 3.3.1 KDP driver (including One UI 9)**, **rework of the model page / settings page / About page**,
> rework of the run log page, stronger environment hiding.

## Added

### KernelSU 3.3.1 KDP driver (experimental)
- The "KernelSU driver version" on the model page gains a **3.3.1 KDP** tier
- Official KernelSU v3.3.1 + Samsung KDP/RKP/DEFEX compatibility patches, built by this repository's own CI (reproducible)
  - the LKM is built against android14-6.1 KMI, loaded from userspace by `ksuinit` with vermagic swapped at runtime
  - the same ksud works across build numbers: DZJ3 (6.1.145-3254743) and One UI 9 (6.1.162-34343818)
- Companion manager: official **KernelSU v3.3.1 (32680)**
- **Verified**: on SM-S9280 / S9280ZHS6EZJ1 (One UI 9) it loads successfully, `ksud 3.3.1 (uapi: 5)`, and `su` works

### Environment hiding
- Settings → Advanced and diagnostics → **Hide su compatibility mode**: turns `su_compat` off after root,
  so the app side can no longer see `/system/bin/su` (the cost: `su` from adb/Termux stops working until a reboot)
- Also cleaned up the leaked `/system/bin/logcat` mount left behind by older versions

### Model page rework
- A **current device (auto-detected)** card at the top: model · build number · kernel string · recommended driver/engine/verified status
- 98260 coverage is now decided by **kernel build number**: EZIF / EZJ1 / EZJB / EZJD are covered automatically
- Entries sharing a payload are merged into a target row (grouped by engine + payload) and expand when needed
- **Selecting no longer returns to the home page automatically** (you stay on the page to compare/change drivers)

### Run log page
- **History logs** became a toolbar-level button that opens a dedicated page (list + full text)
- **The log ID is generated as soon as a run starts**, so you can copy it for feedback even halfway through
- Fixed duplicate IDs: it used to take the first 8 characters of the RUN-ID (identical for every run of one install) → now takes 8 digits of the trailing milliseconds
- When KSU is already loaded and the driver is 3.3.x, a **soft reboot (load modules)** button floats at the bottom (via the patched `ksud soft-reboot`)

### Other
- The settings page is split into "Common / Advanced and diagnostics"
- The About page FAQ is collapsed by default
- New nightly channel and `.github/workflows/nightly.yml` (daily automatic build + rolling pre-release)
- New `docs/UI-GUIDELINES.md` (corner radius/size/spacing rules, must-read before changing the UI)

## Known limitations

- 3.3.1 KDP is an experimental tier: at worst a failed load panics/reboots; module activation depends on one zygote restart
- 98260 can only run once per boot; if it fails, do a real reboot and try again
- The soft reboot behind the manager button uses the official stop/start (framework restart, no kernel restart); the in-App button uses the patched path
- The 3.3.0 driver is still not recommended on 6.1.162 (the stock module occasionally causes a system_server crash loop)

## Verification

Artifacts are named `RootMyS24-v3.7.0-alpha.<commit>-build<code>[-flavor].apk`,
and `SHA256SUMS.txt` ships with the Release.
