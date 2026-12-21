# Community solution: KernelSU 3.3.1 KDP for DZJ3 (experimental)

> Third-party project: <https://github.com/Reallyliked21/dzj3-ksu-331-kdp>
> This page is an **evaluation record** only; it is not an officially supported path. The official default remains 3.2.5 (`ksud-32525`).

## What problem it solves

For DZJ3 (SM-S9280 China, kernel `6.1.145-android14-11-3254743-abS9280ZCS6DZJ3`) our app uses
`ksud-32525` + `--ephemeral`: it **does not run the module stage**, so LSPosed / Zygisk modules are not loaded automatically after late-load.
This community edition ships KernelSU **v3.3.1 + Samsung KDP/RKP/DEFEX patches** and rewrites soft reboot as
"re-run module stage + restart zygote", so modules take effect **without a real reboot**.

## Artifacts and verification (download checked in practice on 2026-11-20)

Release `v3.3.1-dzj3-kdp-0.1`:

| File | Size | SHA-256 (computed after downloading yourself, matches the repository README) |
|---|---|---|
| `kernelsu-331-kdp-dzj3.ko` | 430,856 B | `e5228933d940bbc07cfdd3aaf741f3ea2e70cecf801aa52195f3ad22d33d4bf3` |
| `ksud-331-kdp-dzj3` | 5,177,384 B | `6626e4d6da60c984b30e31c6440229831edc052e175e1477494122e9b7635c9e` |
| `ksud-331-kdp-dzj3-modsoft` | 5,164,448 B | `eb96471cbaacc15cb3faa82e1fd9455b3c7f87c22baf0ea1e5ff4c6f1df872cb` |
| `SHA256SUMS.txt` | 375 B | `f7659cd08b4f81974cd0ee9256c050ffcbba9dd038944a08d9247fd1706b0d05` |

> The checksum only proves "the file you downloaded == the file the README claims", **it does not prove the binary is safe**.
> If you want to use it, build it yourself from KernelSU v3.3.1 + the patches following the repository workflow, rather than using the prebuilt binaries.

## Build method (the repository's `.github/workflows/build.yml`)

1. `git clone --branch v3.3.1 https://github.com/tiann/KernelSU.git`
2. Apply `patches/0001-samsung-kdp.patch` (the KDP/RKP/DEFEX compatibility layer, 40 KB, touching `kernel/Kbuild`, `hook/*`, `userspace/ksud/src/late_load.rs`, etc.)
3. Build the LKM with the DDK image `ghcr.io/ylarod/ddk-min:android14-6.1-20260313` and embed the `.ko` into ksud
4. Optionally apply `patches/0002-soft-reboot-module-effective.patch` (changes `soft_reboot()` from `stop`/`start` to "re-run post-fs-data + service + `setprop ctl.restart zygote`")

## Known limitations (as stated in the community README + our assessment)

- Only one build, DZJ3; a different build number requires re-determining vermagic
- Experimental release, long-term stability unverified; on KDP the official `stop`/`start` soft reboot turns into a real reboot, so **do not press** the soft reboot button in the manager
- ADB Root is not supported (-38); "hide SELinux modifications" is effectively a no-op
- The manager must be the official **KernelSU v3.3.1** (driver 32680); it is not interchangeable with our 3.2.5 manager
- License: KernelSU GPL-3.0, BakaSU Samsung patch MIT; if we bundle it, we must keep LICENSE/NOTICE

## Already merged (option B, 2026-11-20)

- The patches and build pipeline are in the repository: `tools/ksu-kdp/patches/` + `.github/workflows/ksu-kdp.yml`
  (DDK builds the LKM, vermagic set per target, `module_layout` CRC `0xea759d7f` patched in, embedded into ksud)
- App-side asset: `app/src/main/assets/samtimer/ksud-331-kdp` (one copy, shared across KMI `android14-6.1`)
- The device page's "KSU driver version" has a new **3.3.1 KDP (experimental)** option, shown only when the asset exists
- 3.3.x goes through the stock action (which runs the module stage); 3.2.5 still goes through `--ephemeral`
- Companion manager: official **KernelSU v3.3.1** (driver 32680)

> One UI 9 (EZIF/EZJ1/EZJB/EZJD) and DZJ3 are both `android14-6.1` KMI;
> KernelSU v3.3.1's late-load loads via user-space `init_module`, and when vermagic does not match it
> takes the target vermagic from the kernel log, rewrites it and retries, so the same ksud can be used across build numbers.
> **Verified on a real device**: One UI 9 (EZJ1) loaded successfully, see the record at the end of this page; modules still need a zygote restart.

## Other possible paths (original assessment)

| Option | Approach | Cost / risk |
|---|---|---|
| A. Document only | Record it as this page does, do not bundle | Users must find and flash it themselves; but zero risk |
| B. Bundle into the DZJ3 target | Put ksud in `assets/samtimer/targets/S9280ZCS6DZJ3/`, and give the DZJ3 entry an extra "3.3.1 KDP" driver option | Full APK package +5 MB; requires DZJ3 on-device verification; third-party binary compliance and trust concerns |
| C. Server delivery | Upload to the server's `dl/`, add a ksud option with sha256 to `payloads.json`, and let the app download it on demand | No APK size increase; still only applies to the official package; requires on-device verification |

Whichever path is chosen, **DZJ3 on-device verification is a prerequisite** (the device we have is EZJ1 and cannot run this build).

## On-device verification record (2026-11-20, SM-S9280 / S9280ZHS6EZJ1 / One UI 9)

Running `v3.6.4-beta.317-s24` with the KSU driver set to **3.3.1 KDP**:

| Item | Result |
|---|---|
| exploit | Success (`KERNELSU_LIVE`, 98260 chain working normally) |
| Kernel module | `kernelsu 233472 0 - Live` loaded |
| ksud | `ksud 3.3.1 (uapi: 5)`, `/system/bin/su` usable (`u:r:ksu:s0`) |
| KDP compatibility | dmesg `Samsung KDP task-scoped credential install` normal |
| Version substitution | LKM built for EZJ1's `-abS9280ZHS6EZJ1`, cross-build-number load path worked |
| **Module stage** | **Did not take effect**: zygote had already started at boot, and the late-load stage does not restart zygote; `zygisk_vector`/`lspd` are absent from the QQ/system_server maps |
| Manager | The device still had **v3.3.0 (32601)**, which does not match the 3.3.1 driver (32680); must switch to official **v3.3.1** |

> Completing the modules requires one "module-effective soft reboot" (`ksud soft-reboot`: re-run the stage + `ctl.restart zygote`).
> The 98260 parked processes will be killed by this framework restart, carrying a hard-reboot risk (v3.6.2's safe teardown reduces but cannot eliminate it).

### 2026-11-20 on-site re-check: that was a framework restart, not a kernel reboot

It was first recorded as a "hard reboot", and the follow-up re-check overturned that:

| Evidence | Value |
|---|---|
| Kernel uptime | **891 s continuous** (booted at 21:34, the event happened after 21:37) |
| `zygote64` / `system_server` ETIME | **11:15 / 11:14** → only these two restarted |
| `/proc/modules` | `kernelsu` still present (the LKM lives in kernel memory, a framework restart does not unload it) |
| QQ's `/proc/pid/maps` | `zygisk_vector` / `zygisksu` hit **6 places** → the modules really were injected |
| dmesg | No panic / Oops visible (98260's parked processes were killed but nothing broke, v3.6.2's safe teardown worked) |

Conclusions:
- What the manager's "soft reboot" actually executes is the **module-effective path** (re-run the stage + `ctl.restart zygote`),
  not the kernel's official `stop`/`start` — otherwise it would really reboot on KDP;
- What looked like a "reboot" on screen (black screen, home screen rebuilt, adb disconnect) was a **framework restart**; the kernel never rebooted;
- **This is exactly the result we want**: root still present, modules loaded, no hard reboot;
- The only costs: Shizuku's UserService / parked processes were killed, and `state.rooted` in the app turns false,
  but the KSU driver and manager keep working until the next real reboot.

### Soft-reboot entry provided in the app (v3.6.4-beta.318+)

The manager button is unusable, so the app adds a correct entry point:

**Run log page → after a run completes, a "Soft reboot (load modules)" button floats up from the bottom**

- It only appears when `state.rooted` is set and the current driver is 3.3.x (3.2.5's ksud lacks this patch)
- Tap → second confirmation (explaining that parked processes will be killed and there is a hard-reboot risk) → executed via UserService
  `su -c '/data/adb/ksud soft-reboot'`
- The command output is appended to the log page in real time, making it easy to judge success/failure

> The button's show/hide uses `AnimatedVisibility` (slideInVertically + fadeIn),
> following the corner radius and spacing guidelines in `docs/UI-GUIDELINES.md`.

## What official KernelSU's "soft reboot" actually does

`soft_reboot()` in `userspace/ksud/src/soft_reboot.rs` (v3.3.1):

1. `ensure_uapi_version_matched()` —— **skips outright** when the manager's built-in ksud and the kernel uapi do not match;
2. `daemonize_with(true, switch_mnt_ns(1))` —— switches to init's mount namespace;
3. `reset_boot_completed()` —— sets `sys.boot_completed` to 0;
4. `run_stage("emulated-soft-reboot")` —— runs the modules' emulated soft-reboot scripts;
5. Starts the embedded `waitsys` helper process to observe service status;
6. **`stop`** → `on_post_fs_data()` → **`start`** → `on_services()` → wait for `sys.boot_completed` → `on_boot_completed()`;
7. `_exit(0)`.

Key points:

- `stop`/`start` is init's **framework start/stop**, and **the kernel does not reboot**;
- KernelSU's LKM lives in kernel memory, and a framework restart **does not unload it** → so "KSU is still there after a soft reboot" is **by design**, not a KDP special case;
- The official code has **no KDP branch**; the KDP adaptation comes from community patch `0002`, which replaces step 6 with
  "re-run post-fs-data/service + `setprop ctl.restart zygote`", avoiding `stop`/`start` turning into a real reboot on some Samsung builds.

## The two entry points do not run the same ksud

| Entry point | What actually executes | Contains patch 0002 |
|---|---|---|
| KSU manager's "soft reboot" button | The manager APK's built-in `libksud.so soft-reboot` (`KsuCli.getKsuDaemonPath()`) | ❌ Official version |
| This app's log page "Soft reboot (load modules)" button | `/data/adb/ksud soft-reboot` (installed by our ksud-331-kdp) | ✅ Patched |

So: **the manager button always goes through the official stop/start** (even after the manager is upgraded to 3.3.1);
to reliably get the module-effective behavior, use the button in the app (or the command line `/data/adb/ksud soft-reboot`).

Tell the two paths apart in logcat:

- Official: `emulating soft_reboot!` → `stop` → `start`
- Patched: `module-effective soft reboot: post-fs-data / service / restart zygote`

### Addendum: behavior after the manager was upgraded to v3.3.1 (2026-11-20 on site, with timeline corrections)

Manager v3.3.1 (built-in ksud also 3.3.1, uapi 5) and driver 3.3.1 (uapi 5) **match in version**,
so `ensure_uapi_version_matched()` passed → the manager button really executed the official `soft_reboot()`:

- The screen went black first, then the boot animation appeared → from the user's perspective it "looked like a hard reboot"
- But kernel **uptime was continuous** (measured 891 s → kept growing afterwards), and the LKM was still in the `kernelsu` list
- `zygote64` / `system_server` did restart (a framework restart)
- `zygisk_vector` / `zygisksu` appeared in QQ's maps → **the modules completed injection thanks to this zygote restart**
- No panic / Oops in dmesg (98260's parked processes were killed but the safe teardown worked)

Conclusion: **to tell a "soft reboot" from a "hard reboot", do not look at whether the screen shows a boot animation — look at whether the kernel uptime resets.**
The official `soft_reboot()`'s `stop`/`start` makes init replay the boot animation, but neither the kernel nor the LKM is touched.

(The user then did another real reboot: uptime reset to zero, kernelsu disappeared from `/proc/modules`, and the exploit had to be run again — as expected for temporary root.)

#### Timeline (corrected against the device's actual timestamps)

| Time | Event | Manager version |
|---|---|---|
| 21:34 | Real reboot (start of uptime) | v3.3.0 |
| 21:35:55 | Run root (3.3.1 KDP driver), log `◆ late-load 驱动: 3.3.1` | v3.3.0 (not yet upgraded) |
| **21:36:58** | Install the official KernelSU **v3.3.1 (32680)** manager | → **v3.3.1** |
| ~21:37–38 | Tap "soft reboot" in the manager | v3.3.1 (uapi 5, matches the driver) |
| 21:38 | `zygote64` / `system_server` restart; kernel uptime continuous; KSU retained; modules injected | — |
| ~21:53 | Did another **real reboot**, after which root was gone (no kernelsu in `/proc/modules`) | v3.3.1 |

> Correction note: the earlier record stating "manager 3.3.0 + driver 3.3.1 → uapi mismatch → soft reboot skipped" is **wrong**.
> Device evidence `lastUpdateTime=2026-11-20 21:36:58` shows the manager had already been upgraded to 3.3.1 **before** the soft reboot was tapped,
> so `ensure_uapi_version_matched()` passed and the official `soft_reboot()` really executed.
