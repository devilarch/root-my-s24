---
title: "Rooting the China S24 Ultra without unlocking the bootloader: a temporary privilege-escalation approach based on CVE-2026-43499"
date: 2026-08-17
categories: [Android, Security Research]
tags: [S9280, CVE-2026-43499, KernelSU, root-without-unlocking]
---

# Rooting the China S24 Ultra without unlocking the bootloader

> This article documents the complete process of achieving temporary root on a Samsung Galaxy S24 Ultra (SM-S9280 China) **without unlocking the bootloader and without tripping KNOX**: from choosing an approach and the mechanics of the exploit chain, to the pitfalls hit while adapting kernel constants, and the final result of shipping it as a one-tap Android app.

---

## 1. Background: why we need root "without unlocking"

Unlocking the bootloader on Samsung's China models is extremely costly: unlocking trips the KNOX e-fuse (irreversibly), permanently disabling some features (Secure Folder, Samsung Health, Samsung Pay and so on); and Samsung's rev bit (SW REV) mechanism makes downgrading or running a custom kernel extremely hard — once an official new firmware burns the rev bit to a higher value, no older bootloader can be flashed back.

My device went through a long "hassle": starting from One UI 8.0 at rev-4, after flashing to 8.5 the rev bit was burned to 6, the official bootloader relocked itself, and every custom kernel was stopped by AUTH verification. At that point **the only path left was a kernel vulnerability** — leave the bootloader alone and escalate privileges at runtime.

## 2. Choosing the approach: CVE-2026-43499

After research, **CVE-2026-43499** was the final choice: a kernel RCE achieved through a race in the browser/app domain, with a reference implementation verified to work on the Galaxy S24 series (e3q platform). The core chain:

1. **KASLR slide recovery**: recover the kernel base address through a tracefs side channel and locate symbols
2. **Pipe memory preparation**: use pipe page reshuffling + an mm struct leak to obtain controllable kernel memory
3. **CFI/physical memory oracle**: obtain arbitrary kernel read/write through fops routing + pipe pages
4. **Root escalation**: forge a `call_usermodehelper` work item, inject it into the system workqueue, and execute the payload as root
5. **KernelSU late-load**: load kernelsu.ko as root, and let KernelSU Manager take over root management and the module ecosystem

![App home screen](01-home.png)
*Figure 1: RootMyS9280 app home screen*

## 3. Pitfalls hit during adaptation

The exploit chain itself is public research; the real engineering effort is in **adapting a specific firmware**. These are the pitfalls that stuck most:

### 1. kmalloc_caches offsets: wildly different even for builds on the same platform

Although the e3q platform's S928U1 (United States) and S9280 (China) are both 6.1.145 GKI kernels, their **build numbers differ** (33419968 vs 3254743) and the `kmalloc_caches` offset is completely different (0x176c6f8 vs 0x176cbb8). Many of the "universal tools" in circulation simply apply the United States offsets, so on the China model all 16/16 attempts fail at the memory-preparation stage. This was the first thing that had to be corrected.

### 2. F_SETPIPE_SZ EPERM: not a kernel restriction but a leftover process polluting the quota

To prepare the pipes, the exploit needs to grow them to 32 slots, yet `F_SETPIPE_SZ: Operation not permitted` kept appearing on the device. At first we suspected Samsung had added a restriction, but disassembling `pipe_fcntl` confirmed that **the kernel logic is entirely standard** (pipe-max-size 1MB and a soft limit of 16384 pages are both normal). The final diagnosis: an earlier failed exploit attempt had left a `cve43499-hold` process holding 480 already-grown pipes, filling up uid 2000's `pipe_bufs` quota. After `kill`ing the leftover process, the stress test went from 261 failing pipes back to 400/400 all passing.

![Run log](02-log.png)
*Figure 2: app run log (the coarse mode only shows summary progress)*

### 3. The worklist race: a "time bomb" when injecting into the workqueue

When the root stage injects forged work into the `system_unbound` pool's worklist, if **the display driver happens to enqueue real work at the same time**, the exploit's overwrite of the list head turns the real work into an "orphan" — it stays PENDING but the list is broken, so the next `cancel_work_sync` (a screen refresh, for instance) trips the `__list_del_entry_valid` BUG and panics outright. This was exactly the culprit behind the repeated "root obtained successfully, then a reboot a few minutes later".

Fix: **immediately re-check that the worklist is still empty** right before injecting; if real work was enqueued in the meantime, roll back the counter and abandon the attempt. Combined with turning the screen off during the run (which keeps the display driver quiet), this crash source is essentially sealed off.

### 4. KDP and module choice

Samsung kernels have KDP/RKP/DEFEX defenses. The ordinary GKI kernelsu.ko can load and respond on the China model (version 32525), whereas the official reference (S928U1) uses a variant patched for Samsung KDP. For now the ordinary module works fine on the China model, with the kdp variant as a fallback.

## 4. Usage flow

1. Install and start Shizuku (wireless/wired ADB authorization)
2. Open the app and tap "Start Root" (running with the screen off is recommended)
3. Wait for `临时 root 已获得` to appear in the log
4. Install KernelSU Manager (v3.2.5), force-stop it and reopen it; it shows "working \<LKM\> [jailbreak mode]"
5. Install modules as needed: Zygisk-Next → LSPosed → KnoxPatch (restores KNOX features such as Secure Folder)

![KernelSU Manager working state](05-ksu-manager.png)
*Figure 3: KernelSU Manager showing the driver loaded (jailbreak mode)*

![KernelSU module list](06-ksu-modules.png)
*Figure 4: module list — Zygisk-Next / LSPosed / KnoxPatch, etc.*

![About page](03-about-top.png)
*Figure 5: About page — version information and dynamic KNOX status detection*

![Source and license disclosure](04-about-license.png)
*Figure 6: source and license disclosure — tapping an entry opens the repository or shows the full license text*

## 5. Caveats

- **Stay on DZF2, do not upgrade**: newer firmware fixes CVE-2026-43499
- The exploit is probabilistic: retry a few times if it fails, and reboot the phone if necessary (success odds accumulate with attempts)
- Keeping the screen off during the run is recommended; freezing/rebooting mid-run is normal behavior for a kernel exploit
- **The app must be run again after every reboot** (the bootloader is locked, so kernel modules cannot be persisted)
- This approach does not trip KNOX: the e-fuse stays as-is (the app's settings page can check `ro.boot.warranty_bit` in real time)

## 6. Acknowledgements

- [IonStack / NebuSec] for the public CVE-2026-43499 security research
- [Root-My-Galaxy](https://github.com/BuSung-dev/Root-My-Galaxy) unlock-free root reference project
- [KernelSU](https://github.com/tiann/KernelSU) and the Zygisk-Next / LSPosed / KnoxPatch ecosystem

## 7. Source code

The project is open source (GPL-3.0): [github.com/nanoturtle1145/root-my-s9280](https://github.com/nanoturtle1145/root-my-s9280)

> Disclaimer: this article and the project are intended only for security research and maintaining your own devices; using kernel vulnerabilities carries the risk of system crashes and data loss, so do not use them for illegal purposes.

---

> Back to [documentation hub](README.md) · [root README](../README.md)
