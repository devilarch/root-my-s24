<p align="center">
  <img src="docs/banner.png" alt="RootMyS24" width="100%">
</p>

<h1 align="center">RootMyS24</h1>

<p align="center">
  Temporary root for Samsung phones without unlocking the bootloader · root lives until reboot,<br>
  never writes boot, never trips KNOX<br>
  Dual engine: <strong>CVE-2026-98260</strong> (98260 UAF, One UI 9.0 / 6.1.162) ·
  <strong>CVE-2026-43499</strong> (GhostLock, 6.1.145 and earlier)
</p>

<p align="center">
  <a href="https://github.com/NanoTurtle1145/root-my-s24/releases"><img src="https://img.shields.io/badge/version-3.7.2-1E88E5?style=flat-square" alt="Version 3.6.4-beta.1"></a>
  <a href="https://github.com/NanoTurtle1145/root-my-s24/releases"><img src="https://blog.nanoturtle.cn/rms24_api/repo.php?badge=downloads" alt="Downloads"></a>
  <a href="https://github.com/NanoTurtle1145/root-my-s24/stargazers"><img src="https://blog.nanoturtle.cn/rms24_api/repo.php?badge=stars" alt="Stars"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-1E88E5?style=flat-square" alt="GPL-3.0"></a>
  <a href="https://github.com/NanoTurtle1145/root-my-s24/blob/main/CONTRIBUTING.md"><img src="https://img.shields.io/badge/contributing-welcome-1E88E5?style=flat-square" alt="Contributing"></a>
</p>

<p align="center">
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文（台灣）</a> · <a href="README.zh-HK.md">繁體中文（香港）</a>
  &nbsp;|&nbsp; <a href="docs/README.md">Documentation</a> · <a href="CONTRIBUTING.md">Contributing</a> · <a href="docs/PRIVACY.md">Privacy policy</a>
</p>

> **Disclaimer**: for security research and maintenance of devices you own only. Kernel privilege
> escalation carries a risk of system instability, data loss and a bricked device — you accept the
> consequences. Do not use this for unlawful purposes.
> Sharing run logs is optional; how reports are submitted and how device identifiers and IP addresses
> are handled is described in the [privacy policy](docs/PRIVACY.md).

---

## 1. What this is

A **temporary root** tool for Samsung Galaxy devices (mainly the S24 series and foldables):

- **No unlock**: no BL flash, no boot write, `ro.boot.flash.locked` stays 1
- **No fuse trip**: the KNOX e-fuse is untouched (`warranty_bit` stays 0)
- **Semi-persistent**: after every reboot, run the app once to reload the KernelSU driver — a reboot
  leaves the device clean
- **Dual engine**: newer firmware uses **posix-cputimers 98260**, older firmware uses GhostLock 43499
- **One path to KernelSU**: once root is obtained, late-load the KernelSU LKM, which supports modules
  such as Zygisk Next / LSPosed / KnoxPatch

| Engine | Vulnerability | Applicable firmware | Key points |
|---|---|---|---|
| **posix-cputimers 98260** | CVE-2026-98260 (`exec: Cleanup POSIX timers right after de_thread()`, posix-cpu-timers UAF) | One UI 9.0 / kernel 6.1.162 | Implementation follows [SamTimer v1.3](https://github.com/RiosWesley/SamTimer); UMH path, **no cred writes**, does not trip KDP/RKP/DEFEX |
| **GhostLock 43499** | CVE-2026-43499 (rtmutex/futex waiter kernel-stack UAF) | 6.1.145 and earlier | This project's original engine; fixed in newer firmware |

> **On the name**: the formal name of the 98260 engine is **posix-cputimers 98260** (CVE-2026-98260).
> [SamTimer](https://github.com/RiosWesley/SamTimer) is only the reference implementation behind it, not
> the name of this project or engine.

## 2. Quick start

### What you need

| Item | Requirement |
|---|---|
| Device | see the "Supported devices" table below; the firmware build number must be covered |
| Authorization | **Shizuku** (recommended) or the app's built-in "wireless debugging" direct connection |
| Manager | an **officially signed** KernelSU manager matching the driver version (see below) |
| Environment | run with the screen off and system load low; do not switch apps away until a run finishes |

### Three steps

1. **Pick your model and firmware** → choose your build number on the model page
2. **Pick the engine and driver** → One UI 9.0: choose `98260 UAF` + driver `3.2.5`; older firmware:
   choose `GhostLock` (the default driver is fine)
3. **Start root** → after success, install the manager and `su` is available

### The manager version must match the driver

| Driver selected in the app | Which manager to install |
|---|---|
| **3.2.5 (32525)** — default for 98260 | official **v3.2.5 (32525)** |
| 3.3.0 (32601) — experimental | official **v3.3.0 (32601)** |

> With a version mismatch `su` may still work, but the manager will show "not installed" or refuse to
> install modules. Re-signed / forked managers always show "not installed" — the driver only accepts the
> official signature.
> **Do not press "Install / flash" in the manager**: that is a permanent install, it writes boot, and on a
> locked BL it risks bricking the device. Install modules only from the "Modules" page.

### Three hard rules of the 98260 engine

1. **One run per boot** — after a failure or soft reboot, reboot the phone first. Continuing with dirty
   state panics the kernel mid-plant (since v3.6.2 the app blocks this outright)
2. **Do not use the 3.3.0 driver** — on 6.1.162 it puts system_server into a crash loop; use 3.2.5
3. **If you see `parking without reap (zombie held)`, reboot** — that is a protection step (the parked
   process holds the pages) and must not be force-killed

### How to report a problem

Run-log page → "copy ID" (since v3.6.3), then paste the **log ID** into the issue; the template will ask
for model, firmware, kernel, engine and driver automatically. Without an ID, pasting the full log is fine.

## 3. Supported devices

### Confirmed working

| Model | Firmware | Kernel | Payload | Status |
|---|---|---|---|---|
| SM-S9280 (China DZF2) | S9280ZCS6DZF2 | 6.1.145 | `cve-2026-43499-S9280ZCS6DZF2` | baseline, verified on device |
| SM-S9280 (China DZH3) | S9280ZCS6DZH3 | 6.1.145 | same as DZF2 | verified on device, KernelSU 3.3.0 support done |
| SM-S9280 (HK/Taiwan DZE2) | S9280ZHS6DZE2 | 6.1.145 | `cve-2026-43499-dze2` | verified on device (HK and Taiwan share the same build number) |
| SM-S9280 (HK/Taiwan DZH3) | S9280ZHS6DZH3 | 6.1.145 | same as international DZE2 | verified on device (shared internationally) |
| SM-S9280 (China DZG1) | S9280ZCS6DZG1 | 6.1.145 | same as DZF2 | verified on device (merged since v2.5.6) |
| SM-S9210 (China DZI1) | S9210ZCS6DZI1 | 6.1.145 | `cve-2026-43499-S9210ZCS6DZI1` | verified on device (attempt 1/24, e1q) |
| SM-S9260 (Taiwan DZG1) | S9260ZHS6DZG1 | 6.1.145 | HK/Taiwan DZE2 payload | verified on a single device (issue #3) |
| SM-F741N (Korea Z Flip6) | F741NKSS4DZE1 | 6.1.145 | `cve-2026-43499-F741NKSS4DZE1` | verified on device (beta.191, issue #16) |
| SM-F9580 (China Z Fold6) | shares DZF2 | 6.1.145 | same as DZF2 | verified by a Coolapk user |
| SM-S928B (Europe S24 Ultra, One UI 9.0) | S928BXXU6EZIF | 6.1.162 | `cve-2026-43499-S928BXXU6EZIF` | verified on device (2026-10-23) |
| **SM-S9280 (HK/China EZIF, One UI 9.0)** | S9280ZHU6EZIF | 6.1.162 | engine: **posix-cputimers 98260** (implementation follows SamTimer v1.3) | **verified on device (2026-11-07)**, KSU 3.2.5 driver |
| **S24 Ultra EZK1 (S928B/W/U1/U)** | S928BXXS6EZK1 etc. | 6.1.162 | engine: **posix-cputimers 98260** (EZK1-specific target, three addresses +0x1c) | calibrated against the S928U1UES6EZK1 boot.img; untested (all/exp) |
| **W9025 China 心系天下 W25 (DZJ1)** | W9025ZCS4DZJ1 | 6.1.145 | engine: **posix-cputimers 98260** (same kernel as DZJ3, reuses `targets/W9025ZCS4DZJ1`) | passed manual staging in issue #58; app path awaiting device confirmation |
| **SM-S721B Europe S24 FE (EZJ6)** | S721BXXUFEZJ6 | 6.1.162 | engine: **posix-cputimers 98260** (FE-specific target, rebuilt 2026-12-19 against the FEZJ6 boot.img) | untested (all/exp), awaiting device verification after the `RMS_PHYS_SCAN` fix (issue #51) |
| **SM-S721B Europe S24 FE (EZIF)** | S721BXXUEEZIF | 6.1.162 | engine: **posix-cputimers 98260** (same r12s kernel as EZJ6, shared target) | untested (all/exp), awaiting device verification (issue #49/#51) |
| SM-S921E (International S24, One UI 9.0) | S921EXXU3DZIF | 6.1.162 | engine: 98260 UAF (same kernel build 34343818 as EZIF) | verified on device (2026-11-07, issue #33) |
| SM-S928B (Europe S24 Ultra, EZJ1) | S928BXXS6EZJ1 | 6.1.162 | engine: 98260 UAF (same 34343818) | verified on device (2026-11-10, issue #32) |
| SM-S928B (Europe S24 Ultra, EZJB / EZJD) | S928BXXU6EZJB / …EZJD | 6.1.162 | engine: 98260 UAF (same 34343818, userspace update) | verified on device (issue #45, kernel unchanged; covered uniformly by kernel build number) |
| SM-S9280 (HK/China EZJ1) | S9280ZHS6EZJ1 | 6.1.162 | engine: 98260 UAF (dedicated EZJ1 entry) | verified on device (4 independent installs in cloud logs) |
| SM-F9560 (HK Z Fold6 DZH5) | F9560ZCS4DZH5 | 6.1.145 | shares the DZF2 payload | verified on device (10 independent installs in cloud logs + issue #36) |
| SM-F956N (Korea Z Fold6 EZIH) | F956NKSU4EZIH | 6.1.162 | shares the S928B EZIF payload | verified on device (6 independent installs in cloud logs) |
| W9025 (China W25 DZH5) | W9025ZCS4DZH5 | 6.1.145 | shares the DZF2 payload | verified on device (3 independent installs in cloud logs) |
| W9025 (China W25 DZG3) | W9025ZCS4DZG3 | 6.1.145 | shares the DZF2 payload | verified on device (4 independent installs in cloud logs, all successful) |

### Calibrated, awaiting device verification

| Model | Firmware | Kernel | Payload | Notes |
|---|---|---|---|---|
| SM-S9280 (HK/Taiwan CZA1) | S9280ZHS4CZA1 | 6.1.128 | `cve-2026-43499-cza1` | shared by HK and Taiwan |
| SM-S9280 (China CZA1) | S9280ZCS4CZA1 | 6.1.128 | `cve-2026-43499-cza1-chc` | data segment offset +0x10000 |
| SM-S9280 (China CZB2) | S9280ZCS4CZB2 | 6.1.128 | `cve-2026-43499-czb2` | separate calibration + 32525 ksud |
| SM-S9210 (China BYH7, One UI 7) | S9210ZCU4BYH7 | 6.1.99 | `cve-2026-43499-byh7` | generation before 6.1.145 |
| SM-S9310/S9360/S9380 (China S25, One UI 8.5) | S9310/S9360/S9380ZCSCCZG1 | 6.6.98 | `cve-2026-43499-czg1` | Android 15 kernel line, separate payload |
| SM-S928B (Europe, One UI 8.0) | S928BXXS4CZA1 | 6.1.128 | `cve-2026-43499-S928BXXS4CZA1` | same build number as HK CZA1 but `.rodata` differs by 8 bytes, **not interchangeable** |
| SM-S928B (Europe, One UI 7.0) | S928BXXU4BYD9 | 6.1.99 | `cve-2026-43499-S928BXXU4BYD9` | separate calibration |
| SM-S928B (Europe, One UI 6.1) | S928BXXU4AXK5 | 6.1.75 | `cve-2026-43499-S928BXXU4AXK5` | earliest 6.1 generation this app supports |
| W9023N (China 心系天下 W23) | W9023ZCSAIZF1 | 5.10.236 | `cve-2026-43499-W9023ZCSAIZF1` | cape/SM8450, Android 12, beta |
| **S24 series China DZJ3 (S9280 / S9210)** | S9280ZCS6DZJ3 · S9210ZCS6DZJ3 | 6.1.145 | engine: **98260 UAF** (per-target `targets/{S9280,S9210}ZCS6DZJ3`) | community calibration (#40/PR #44) + maintainer-confirmed verification; e1q verified on hardware by mrlihx (same kernel image) |

### Imported payloads (not verified on-device by this app)

The entries below are ported from RootMyGalaxy and calibrated at runtime against KASLR. They only appear
after enabling "Enable untested payloads" in settings:

| Series | Platform / kernel | Coverage |
|---|---|---|
| S23 (S9110/S9160/S9180) | 5.15 | China FZE3 / FZG1, HK FZE3+ |
| S24 (S9210/S9260/S9280) | 6.1.145 | China DZE2 / DZF2 / DZG1, HK/Taiwan DZG1 |
| S25 (S9310/S9360/S9370/S9380) | 6.6 | China BZA1 / BZC1 / CZF1 / CZG1, HK CZG1 |
| S26 (S9420/S9470/S9480) | 6.12 | China AZG1 |
| Foldables | 5.15 / 6.1 / 6.6 | Z Flip5/6/7 and Z Fold5/6/7 China, F956U US, F966B Europe |
| W series (心系天下) | 6.1 / 6.6 | W25 DZF2/DZG3, W26 BZG3/BZF1 |

> Firmware with the same kernel symbols on the same platform (e3q/e1q) and the same build number can be
> used directly; HK and Taiwan share the same payload for the same build number. Crossing build numbers
> requires a symbol-by-symbol comparison and correction; crossing platforms or major versions requires a
> full recalibration, and the vulnerability may already be fixed. See the
> [documentation index](#9-documentation) for the adaptation method and per-target calibration reports.
>
> **The EZIF entry also covers EZJ1 (S9280ZHS6EZJ1 / S928BXXS6EZJ1)**: the kernel build number is the same
> `34343818`, only the build string is new. Use the 98260 engine + the 3.2.5 driver (do not use 3.3.0 — that
> module puts system_server into a crash loop on 6.1.162).
>
> **The China DZF2 payload covers DZE2–DZH3 since v3.5.0** (the same 6.1.145 kernel line); the
> international DZE2 payload covers DZE2–DZG1.
>
> ⚠ **The US S24 series (SM-S921U / S926U1 / S928U / S928U1) is not supported yet.** Adaptation is done per
> kernel build number: the US DZF2 build number differs from the China one, `kmalloc_caches` is 0x176c6f8
> (US) vs 0x176cbb8 (China). The US S24+ (S926U1/XAA) DZE2 has been calibrated
> (`cve-2026-43499-dze2-xaa`, the p0 fingerprint regenerated against the US kernel) but is not shipped
> because it lacks on-device verification; no boot image has been obtained for S928U/U1 yet, and its
> `.rodata` string area has not been checked.

## 4. Engines and drivers (advanced)

### The 98260 UAF chain

```
timer UAF → pipe read/write primitive → forged workqueue → call_usermodehelper
→ uhexec → bind-mount KDP ksud in a private mount ns → late-load the KernelSU driver
```

- the exploit runs inside the **persistent Shizuku UserService process**, so switching apps away from the
  foreground does not kill it
- on failure `parking without reap (zombie held)` is a protection step: it keeps the victim a zombie
  forever so the kernel never reaches the cleanup path that would panic
- since v3.6.2 there is a **safe unlink**: before parking, the roots of the held victim's 3 CPU-clock
  timerqueue trees are nulled, so a soft reboot no longer escalates into a hard reboot (the patch was
  submitted upstream as [SamTimer PR #2](https://github.com/RiosWesley/SamTimer/pull/2))

### 98260 coverage is decided by **kernel build number**

The common 98260 payload is only calibrated per kernel build, so coverage is not decided by the build
string but by the build number inside `uname -r`
(e.g. `6.1.162-android14-11-34343818-abS928BXXU6EZJB` → `34343818`):

- firmware with the **same kernel build number** shares one payload: EZIF / EZJ1 / EZJB / EZJD … these
  userspace updates (system updates that only change userspace and leave the kernel alone) are covered
  automatically, with no new entry per release
- if the kernel build number changes (Samsung swapped the kernel) → a new target is required, and the app
  warns before it starts

### Per-target layout of the 98260 payload

The common payload is `samtimer/libtimer` (covering EZIF/EZJ1). Adaptation for other build numbers is
layered on top using the convention below, **without modifying the common payload**:

```
app/src/main/assets/samtimer/targets/<TAG>/libtimer   # required, payload compiled per build number
app/src/main/assets/samtimer/targets/<TAG>/uhexec     # optional, only if different from the common one
app/src/main/assets/samtimer/targets/<TAG>/ksud       # optional, only if the common 3.2.5 cannot load
```

- `<TAG>` = the full build number in upper case (e.g. `S9280ZCS6DZJ3`); at runtime the targets directory
  takes priority and falls back to the common payload when missing
- currently merged: `S9280ZCS6DZJ3`, `S9210ZCS6DZJ3` (community contribution PR #44 + mrlihx's e1q port;
  same kernel, so since v3.7.2 e1q also ships in the s24 package)
- for the adaptation flow and PR requirements see [CONTRIBUTING.md](CONTRIBUTING.md) → "98260 payload
  adaptation"

### Driver versions

| Version | Applies to | Notes |
|---|---|---|
| **3.2.5 (32525)** | 98260 engine (default) | **recommended**. `--ephemeral` late-load: no write to /data/adb, no module stage, no automatic manager launch, no soft reboot |
| 3.3.0 (32601) | GhostLock on older firmware / experimental | supports SELinux hiding; on 6.1.162 the stock module occasionally puts system_server into a crash loop, so it is **not recommended** with the 98260 engine |

The version list is delivered online by the server and only applies to firmware that provides that driver;
inapplicable firmware automatically falls back to the default driver with a notice.

### BakaSU kernel mode (experimental)

The "BakaSU kernel (experimental)" switch in settings (off by default) uses a Samsung-adapted BakaSU LKM:

- verified only on **SM-S9280 / S9280ZCS6DZH3 (6.1.145)**
- must be re-run after every boot; **do not press "Install / flash" in the manager**
- see [docs/bakasu-kernel-mode.md](docs/bakasu-kernel-mode.md); build repository
  <https://github.com/NanoTurtle1145/BakaSU-S9280>

## 5. Caveats

- **Stay on an adapted firmware**: an update may patch the vulnerability; for new firmware check the build
  number against the "Supported devices" table first
- the exploit succeeds probabilistically: GhostLock can simply be retried, but with 98260 **a failure means
  reboot**
- during a run, keep the screen off, do not switch apps, and do not enable power saving; success rates drop
  sharply under high system load
- after every reboot you must run "Start root" once more
- **do not linger after a run**: the exploit leaves parked processes holding kernel pages, so reboot when
  you are done; avoid long periods of high load (games / many background apps / repeated screen locks)
- **the manager version must match the driver** and it must be officially signed (see "2. Quick start")
- **environment hiding**: Settings → Advanced & diagnostics → "Hide su compatibility mode" turns off
  `su_compat` after root, so apps cannot see `/system/bin/su`; the trade-off is that `su` from adb/Termux
  stops working until the next reboot
- the 3.3.0 driver is unstable on 6.1.162 (system_server crash loop → RescueParty → full device reboot)

## 6. Version history

| Version | Date | Highlights |
|---|---|---|
| [v3.8.0-beta.1](docs/release-v3.8.0-beta.1.md) | 2026-12-05 | reverted the wrong alpha.4 block; EZK1/F9560/W9025 support |
| [v3.8.0-alpha.3](docs/release-v3.8.0-alpha.3.md) | 2026-12-05 | EZK1 recalibrated (three +0x1c addresses), 98260 support restored (untested) |
| [v3.8.0-alpha.2](docs/release-v3.8.0-alpha.2.md) | 2026-12-05 | new SM-F9560 Z Fold6 DZJ1; UFEZJ6 payload awaiting rebuild |
| [v3.8.0-alpha.1](docs/release-v3.8.0-alpha.1.md) | 2026-12-01 | engine renamed posix-cputimers 98260 + forced guidance; W9025 DZJ1 / S24 FE UFEZJ6; EZK1 conclusion corrected (calibration pending) |
| [v3.7.2](docs/release-v3.7.2.md) | 2026-11-28 | DZJ3 promoted to verified and moved into the official s24 package (11 entries); extended to SM-S9210 (e1q) |
| [v3.7.1](docs/release-v3.7.1.md) | 2026-11-28 | fixed 3.7.0 payload packaging: restored 9 entries (DZJ3/S24 FE etc.) to all/exp and the verified entries to s24/fold/w |
| [v3.7.0](docs/release-v3.7.0.md) | 2026-11-28 | stable: KernelSU 3.3.1 KDP, S24 FE calibration, kernel-build safety gate, model/settings/log page rework |
| [v3.7.0-alpha.1](docs/release-v3.7.0-alpha.1.md) | 2026-11-20 | alpha: KernelSU 3.3.1 KDP (incl. One UI 9), automatic detection on the model page, settings split into two pages, log page rework |
| [v3.6.4-beta.1](docs/release-v3.6.4-beta.1.md) | 2026-11-14 | pre-release: per-target payloads (first DZJ3), #35 module disable changed to a disable marker |
| [v3.6.3](docs/release-v3.6.3.md) | 2026-11-10 | on-device run-log archiving + log IDs, local log history |
| [v3.6.2](docs/release-v3.6.2.md) | 2026-11-08 | safe unlink (a soft reboot no longer becomes a hard reboot), one attempt per boot enforced |
| [v3.6.0](docs/release-v3.6.0.md) | 2026-11-07 | new 98260 UAF engine (dual-engine switching) |
| [v3.5.x](docs/README.md#1-getting-started) | 2026-10 | KSU 3.3.0 support, Europe EZIF support, BakaSU experiment, region grouping, etc. |

The full history is grouped by release in [docs/README.md](docs/README.md).

## 7. Project layout

```
RootMyS24/
├── app/                     main app (Kotlin + Jetpack Compose)
│   └── src/main/
│       ├── kotlin/cn/nanoturtle/rootmys9280/manager/
│       │   ├── rootmy/      core escalation flow (RootViewModel / engines / UserService / payload selection)
│       │   ├── ui/          Compose UI (home / model / settings / logs / about)
│       │   ├── data/        log parsing and local storage
│       │   ├── net/         server endpoints (announcements / payload manifest / log upload)
│       │   └── ipc/, di/    inter-process communication and dependency injection
│       ├── cpp/             exploit sources
│       │   ├── timer_samtimer.c        98260 UAF common payload (with safe unlink)
│       │   └── targets/<TAG>/          offsets.h per build number (e.g. S9280ZCS6DZJ3)
│       ├── aidl/            UserService interfaces (IRootService / IRootCallback)
│       ├── assets/
│       │   ├── cve-2026-43499*        GhostLock payloads and root helper
│       │   └── samtimer/              98260 engine: libtimer / uhexec / action scripts / ksud
│       │       └── targets/<TAG>/     per-target payloads
│       ├── res/            localized resources (20+ languages)
│       └── AndroidManifest.xml
├── manager-ui/              shared manager UI module
├── services/manager-service/ foreground service module
├── server/                  self-hosted endpoints (announcements / payload manifest / forum / stats)
├── tools/                   build and release scripts (ci_release / release_flavors / split_assets)
├── docs/                    documentation: release notes, calibration reports, internals, privacy policy
├── .github/workflows/       CI: signed build + GitHub Release
└── .github/ISSUE_TEMPLATE/  issue templates (bug / success report / feature request)
```

What each directory is for:

| Directory | Responsibility |
|---|---|
| `app/src/main/kotlin/.../rootmy/` | dual-engine scheduling, Shizuku/wireless-debugging authorization, payload and driver selection, late-load, logging |
| `app/src/main/cpp/` | exploit and payload sources (put `targets/<TAG>/offsets.h` per target) |
| `app/src/main/assets/` | binary payloads and scripts shipped with the app (the build chain lives on the developer side) |
| `server/` | the app's online features: announcements, payload/driver manifests, run statistics, forum |
| `tools/` | helper scripts for the release pipeline |
| `docs/` | all documentation (index in [docs/README.md](docs/README.md)) |

## 8. Building

```sh
./gradlew :app:assembleDebug    # debug APK
./gradlew :app:assembleRelease  # release APK (bring your own signing config)
```

The version is derived from git (`versionCode` = commit count, `versionName` = nearest tag); pre-release
channels append a suffix:

```sh
./gradlew :app:assembleRelease -Prms24Channel=alpha1   # engine experiment build
./gradlew :app:assembleRelease -Prms24Channel=beta1    # model/firmware adaptation preview
./gradlew :app:assembleRelease -Prms24Channel=nightly  # daily automated build (rolling pre-release)
./gradlew :app:assembleRelease -Prms24Channel=stable   # stable release
```

Artifacts are named `RootMyS24-v{version}-{channel}-build{versionCode}.apk`.

> Channel semantics: `alpha` = engine/framework experiments, `beta` = model/firmware adaptation previews,
> `nightly` = daily automated builds (rolling pre-releases only), `stable` = official releases.
> Pushing a tag to GitHub triggers `.github/workflows/release.yml`, which builds and signs automatically and
> publishes a Release (see [docs/ci-release.md](docs/ci-release.md)).

The payloads (exploit / root helper / ksud) are bundled in `app/src/main/assets/`; maintaining the build
chain is the developer's responsibility.

## 9. Documentation

The full index is in [docs/README.md](docs/README.md).

| Category | Documents |
|---|---|
| Getting started | [Quick start](#2-quick-start) · [Contributing](CONTRIBUTING.md) · [Authorization plan](docs/auth-plan.md) · [Privacy policy](docs/PRIVACY.md) |
| Design | [UI design guidelines](docs/UI-GUIDELINES.md) (required reading before changing the UI) |
| Internals | [How it works](docs/technical-principles.md) · [research repo VULNERABILITY_ANALYSIS.md](https://github.com/NanoTurtle1145/samsung-root-research/blob/main/VULNERABILITY_ANALYSIS.md) |
| Adaptation | [Full adaptation guide ⭐](docs/adaptation-guide-full.md) · [Adaptation methodology](docs/adaptation-guide.md) · [CONTRIBUTING → model adaptation](CONTRIBUTING.md#model-adaptation-the-most-valuable-contribution) |
| Calibration reports | [DZJ3 (98260)](docs/port-98260-S9280ZCS6DZJ3.md) · [S9210 DZI1](docs/port-e1q-S9210ZCS6DZI1.md) · [DZE2](docs/dze2-target-complete.md) · [CZA1](docs/cza1-target-complete.md) · [DZG1](docs/dzg1-target-complete.md) · [F741N DZE1](docs/f741n-dze1-target-complete.md) · [S928B EZIF](docs/s928b-ezif-target-complete.md) · [BYH7](docs/byh7-target-complete.md) |
| Logs and troubleshooting | [Reading run logs](docs/run-log-analysis.md) · [Success-rate analysis](docs/run-log-success-analysis.md) · [SM-S9380 field report](docs/sm-s9380-rmg-root-experience.md) |
| Release and CI | [Release notes index](docs/README.md#1-getting-started) · [CI and releases](docs/ci-release.md) · [Per-series builds](docs/separate-builds.md) |
| Experimental | [BakaSU kernel mode](docs/bakasu-kernel-mode.md) · [DirtyFrag engine plan](docs/dirtyfrag-engine-plan.md) |

## 10. How it works (summary)

- **98260 UAF**: a timing flaw in `exec: Cleanup POSIX timers right after de_thread()` produces a
  use-after-free of posix-cpu-timers' `timerqueue_node`. A pipe read/write primitive forges a workqueue →
  `call_usermodehelper` executes uhexec as root, which bind-mounts the KDP ksud in a private mount ns and
  late-loads. **No cred writes**, so the credential protections of KDP/RKP/DEFEX are not triggered.
- **GhostLock 43499**: a use-after-free of an rtmutex kernel stack. Rolling back a PI-futex chain deadlock
  triggers the wrong cleanup path, leaving a dangling pointer to a freed kernel stack; the stack is reused
  to forge an `rt_mutex_waiter` and obtain physical memory read/write, which bypasses KASLR, downgrades
  SELinux, runs a helper as root and finally late-loads KernelSU.

Neither chain modifies a persistent partition: the bootloader stays locked and the KNOX e-fuse is not
tripped. See [docs/technical-principles.md](docs/technical-principles.md) for details.

## 11. Project data

> Anonymous aggregate statistics (the app's optional run-log sharing): no IP, city or any device
> identifier is included; the charts are generated dynamically by the project server.

<p align="center">
  <img src="https://blog.nanoturtle.cn/rms24_api/stats.php?svg=summary" alt="Usage statistics" width="100%">
</p>

<p align="center">
  <img src="https://blog.nanoturtle.cn/rms24_api/stats.php?svg=outcome" alt="Run outcome breakdown" width="100%">
</p>

<p align="center">
  <img src="https://blog.nanoturtle.cn/rms24_api/stats.php?svg=firmware" alt="Firmware build distribution" width="100%">
</p>

<p align="center">
  <img src="https://blog.nanoturtle.cn/rms24_api/repo.php?svg=overview" alt="Repository overview" width="100%">
</p>

<details>
<summary>More charts (region distribution / star growth / issue-PR history / downloads)</summary>

<p align="center">
  <img src="https://blog.nanoturtle.cn/rms24_api/stats.php?svg=country" alt="User region distribution" width="100%">
</p>

<p align="center">
  <img src="https://blog.nanoturtle.cn/rms24_api/repo.php?svg=stars" alt="Star growth history" width="100%">
</p>

<p align="center">
  <img src="https://blog.nanoturtle.cn/rms24_api/repo.php?svg=activity" alt="Issue / PR history" width="100%">
</p>

<p align="center">
  <img src="https://blog.nanoturtle.cn/rms24_api/repo.php?svg=downloads" alt="Release downloads" width="100%">
</p>

</details>

## 12. Credits

- [CVE-2026-43499](https://github.com/NebuSec/CyberMeowfia/tree/main/IonStack/CVE-2026-43499) security
  research (IonStack / NebuSec)
- [SamTimer](https://github.com/RiosWesley/SamTimer) — reference implementation for the 98260 engine; the
  safe-unlink patch was contributed back as [PR #2](https://github.com/RiosWesley/SamTimer/pull/2)
- [mrlihx/galaxy-s24-e1q-dzj3-temp-root](https://github.com/mrlihx/galaxy-s24-e1q-dzj3-temp-root) — the
  DZJ3 port to SM-S9210 (e1q) and its on-device verification (evidence for the shared kernel image)
- [Root-My-Galaxy](https://github.com/BuSung-dev/Root-My-Galaxy) /
  [Root-My-Galaxy-Payloads](https://github.com/BuSung-dev/Root-My-Galaxy-Payloads) — reference
  bootloader-free root project and payloads (Apache-2.0)
- [KernelSU](https://github.com/tiann/KernelSU) (GPL-2.0)
- [Zygisk-Next](https://github.com/Dr-TSNG/ZygiskNext) · [LSPosed](https://github.com/LSPosed/LSPosed)
  (GPL-3.0) · [KnoxPatch](https://github.com/salvogiangri/KnoxPatch)
- [Vector](https://github.com/JingMatrix/Vector) UI template (Material 3 / ambience)
- and everyone who filed an issue or tested a new firmware

## License

[GNU General Public License v3.0](LICENSE). Third-party component licenses are listed in THIRD_PARTY_NOTICES
(see [docs/README.md](docs/README.md)) and in the notices inside each payload directory.
