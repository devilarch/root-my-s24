## This release: Korea Z Flip6 (SM-F741N) support + multi-model and experimental capabilities go official

The cumulative updates after v3.5.0 ship as **v3.5.1 stable**: adding official support for the Korea
Galaxy Z Flip 6 (SM-F741N) (verified on a real device in beta.191), and folding W23, DZI1, the BakaSU experimental kernel mode
and the DirtyFrag engine —— content previously on the beta/alpha lines —— into the official package.

> **Not included**: the United States S24+ (SM-S926U1 / XAA) DZE2 dedicated payload has finished calibration (issue #10),
> but there is still no real-device test feedback, so it is **not released in v3.5.1** (it will go out after testing).

---

## 1. New models / firmware

- **SM-F741N Korea Galaxy Z Flip 6 (b6q / F741NKSS4DZE1, kernel 6.1.145-android14-11-33418572)**
  - dedicated calibrated payload `cve-2026-43499-F741NKSS4DZE1`;
  - dedicated KernelSU 3.3.0 (32601) driver `ksud-f741n-32601` (vermagic matched byte for byte, no 3.2.5 fallback for this model);
  - beta.191 was verified on a real device by a Korea user (issue #16), and from this release on it ships as "verified".
- **SM-S9210 China DZI1 (One UI 8.5)**: new dedicated payload and entry.
- **SM-W9023N (心系天下 W23, Fold4 / cape / 5.10.236)**: calibration and payload integration finished (experimental).
- **DirtyFrag engine (alpha, off by default)**: KMI detection and engine dispatch framework, native engine implementation,
  ESP loopback self-check; an experimental entry is provided in settings.

## 2. BakaSU experimental kernel mode (new)

- The settings card gains a **"BakaSU kernel (experimental)"** switch (off by default): the root flow then switches to Samsung-adapted
  BakaSU LKM (KDP / RKP / DEFEX adapted) and installs the BakaSU manager automatically.
- Only **SM-S9280 / DZH3** has been verified on a real device (the manager shows "working / LKM / jailbreak mode");
  it is a per-boot temporary root, it does not flash boot and does not touch Knox.
- See `docs/bakasu-kernel-mode.md`; build/script repository:
  <https://github.com/NanoTurtle1145/BakaSU-S9280>.

## 3. Features and fixes

- **Wireless debugging**: fixed "falsely reports already rooted" and "the payload cannot be pushed"; fixed the pairing crash and the silent hang (three separate defects).
- **Payload status**: unknown payloads show an "Unknown" badge (three-state determination); official builds are distinguished from fork builds,
  avoiding statistics contamination and payload conflicts.
- **KernelSU asset delivery**: the App reports versionCode, and the server delivers the matching KSU driver asset per version.
- **UI**: settings page groups reorganised, About page collapsed and merged; beta version naming unified to
  `<基版本>-<渠道>.<versionCode>`.
- **Feedback loop**: feedback credentials + developer replies + online payload download capability.
- **Localization**: added Hong Kong Traditional Chinese (zh-HK) support; the four-language READMEs and the documentation center were synced.

## 4. Not included (important)

- **United States S24+ (SM-S926U1 / XAA) DZE2 payload**: `e2q-S926USQS6DZE2` has finished calibration
  (the US/Hong Kong `.rodata` string area differs by 0x2e, `nfnetlink_log` 0x016a61b8, p0 fingerprint regenerated;
  see `docs/dze2-xaa-target-complete.md`), but there is still no real-device testing on S926U1, so **v3.5.1 does not include**
  that firmware entry, and the payload asset is **not packaged into the APK** (staged in `app/unreleased-payloads/`, including restore steps; it will be released once verification passes). The Hong Kong/Taiwan DZE2 entries are unaffected.

## System requirements

- Model: see "Supported devices" in the root README (S24 series, some S23/S25 models, Z Flip/Fold series and W23)
- System: Android 12 or above (Samsung One UI, see the support list for specific firmware)
- Authorization: Shizuku or direct wireless debugging
- Manager: KernelSU 3.3.0 (32601, recommended) or 3.2.5 (32525, fallback), chosen per model

## Known issues

- BakaSU mode is experimental: the flow must be re-run on every boot, `selinux_hide` is unavailable, and **do not** tap
  "install/flash" inside the manager (it writes boot and risks bricking the device).
- Some third-party ported payloads (S23/S25/S26/foldable series and so on) are still marked "untested"
  and only show after enabling "untested payloads" in settings.

## Artifact verification

- APK: `RootMyS24-v3.5.1-release.apk`
- SHA-256: `54292ce5b5dfada2e86fc77aeff6565872054219f1ab03a727b856e6f124d32d`
