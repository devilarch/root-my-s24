# RootMyS24 v3.8.0-alpha.1

Prerelease (alpha). Three items: **engine rename + forced guidance towards 98260**, **new support for W9025 DZJ1 / S24 FE UFEZJ6**, and **a correction of the EZK1 conclusion**.

## 1. Engine rename: posix-cputimers 98260

The official name of the 98260 engine is unified as **posix-cputimers 98260** (CVE-2026-98260 / posix-cpu-timers UAF).

- the old names `SamTimer` / `98260 UAF` are replaced everywhere in engine selection, run logs and the README/docs
- `SamTimer` survives only as an acknowledgement of the **implementation reference**, no longer as an engine/project name
- the internal enum is likewise renamed `POSIX_CPUTIMERS_98260` (logs write `引擎: posix-cputimers 98260`)

## 2. Forced guidance towards 98260 (popularisation)

Cloud statistics (8,030 run logs) show:

| Engine | Runs | Execution success rate |
|---|---:|---:|
| GhostLock 43499 | 6,385 | **37.0%** |
| posix-cputimers 98260 | 1,483 | **95.3%** |

And on new kernels GhostLock is basically dead: DZJ3 0%, EZJ1 2.7%, EZJB 5.1%.

Therefore:

- **hard interception before starting**: when auto-detection recommends 98260 but the user picked GhostLock → fail immediately with a hint to use "recommended configuration" on the model page, without triggering the exploit
- **dissuasion on the engine tab**: picking GhostLock for firmware that has a calibrated 98260 payload shows the red hint "GhostLock 43499 is fixed / basically unusable on this kernel (cloud-measured 0%–5%)"

## 3. New model support

### W9025 China 心系天下 W25 · DZJ1 (issue #58)

The community found that `W9025ZCS4DZJ1` and `S9280ZCS6DZJ3` are the same kernel binary
(107,299 symbols, BTF 5,982,931 B, key symbol offsets identical):

- new `targets/W9025ZCS4DZJ1/libtimer` (reusing the DZJ3 payload)
- entry: **W9025 China 心系天下 W25 · DZJ1** (posix-cputimers 98260 / 3.2.5, `tested=true`)
- 43499 is fixed in that kernel, so only 98260 is used

### S24 FE Europe · S721BXXUFEZJ6 (issue #51)

A user provided boot.img; after recovering vmlinux its kallsyms / BTF were confirmed to be
**completely identical** to `S721BXXUEEZIF` (the already calibrated r12s target), only rebuilt on 2026-10-19:

- new `targets/S721BXXUFEZJ6/libtimer` (reusing the r12s payload)
- entry: **SM-S721B Europe S24 FE · EZJ6** (currently `tested=false`, released to all/exp first for observation)
- reason for the earlier failure: there was no such target directory → it fell back to the shared e3q libtimer

## 4. Correction of the EZK1 conclusion (important)

Since 3.7.0-alpha.4, **EZK1 was judged "98260 fixed" and blocked permanently**. That conclusion was **wrong**:

- EZK1 is a **rebuilt kernel** (`Mon Nov 9 00:05:06 UTC 2026`); the old EZIF payload addresses do not match → 4-second reboot
- XDA already has cases of 98260/SamTimer succeeding on EZK1 (community feedback)
- so EZK1 merely **needs per-build calibration**, the vulnerability was not fixed

What this release does:

- the App still **temporarily intercepts** 98260 by build code `EZK1` (to stop users from triggering reboots with the old EZIF payload),
  but the copy now reads "EZK1 is a rebuilt kernel; current payload addresses do not match and will reboot; a dedicated payload is being calibrated"
- the suggestion to "downgrade to EZJ1" is withdrawn
- once the `S928BXXS6EZK1` boot.img is available it will be calibrated following the FE procedure, and the interception lifted afterwards

## 5. Other

- the 2026-11-09 entry in `KNOWN_BAD_KERNEL_BUILD_DATES` is withdrawn (wrong conclusion)
- issues closed/reopened: #53/#59 reopened pending calibration; #54/#55 explanations corrected

## Known issues

- EZK1: waiting for boot.img calibration
- SM-M566B (Exynos 1480): the 98260 chain reaches plant, but the M56 target is missing, calibration in progress
- S24 FE r12s: the physical base address needs an `RMS_PHYS_SCAN` scan (since alpha.3), still awaiting real-device confirmation
- DZJ3 cred write has no effect (#52): the cred selection logic needs changing
