## This release: KernelSU 3.3.0 support complete

S24 Ultra China (DZH3 line) officially joins **KernelSU 3.3.0 (versionCode 32601)** support,
and fixes the signature hash problem that made the manager show "not installed".

Real-device verification (SM-S9280 / S9280ZCS6DZH3 / Android 16):

```
LKM
工作中 [越狱模式]
版本：32601-2
管理器版本 v3.3.0 (32601-2)
SELinux 状态 强制执行        ← selinux_hide 生效
/proc/modules: kernelsu 221184 1 - Live
```

---

## 1. KernelSU 3.3.0 (32601) support

- **3.3.0 driver support added**: the kernel module is built against the DZH3 kernel (`6.1.145-android14-11-3254743-abS9280ZCS6DZH3`),
  vermagic byte-for-byte aligned, 0 missing imported symbols, 0 CRC mismatches.
- **Key fix: the module's Manager signature hash** While building the module, `KSU_EXPECTED_HASH` /
  `KSU_EXPECTED_SIZE` were mistakenly overridden with the self-signed certificate (`12daafaa…` / `0x318`), so the kernel only accepted the self-signed manager;
  yet what actually gets installed is the official KernelSU manager (`c371061b…`), so `Natives.is_manager` was always `false`
  and the manager home page showed "not installed + jailbroken".
  The override has now been removed and the Kbuild defaults restored (which were the official manager certificate hash `c371061b19d8c7d7…` / `0x33b` to begin with).
- **selinux_hide takes effect**: the manager's "SELinux status" shows **enforcing**.
  This is a capability unique to 3.3.0 (3.2.5 cannot do it), and the core motivation for this release's support.
- Companion: please use the **official v3.3.0** manager (versionCode 32601).

## 2. KernelSU driver version selection

- The device page gains a **separate "KernelSU driver version" tab** (it used to be mixed into the chip filter and repeated on every card,
  which was confusing); it currently offers two options, `3.2.5` and `3.3.0`.
- The version list **is delivered online by the server**, and the first item is the default (the DZH3 line now defaults to 3.3.0).
- Versions take effect per model/firmware (the server's `devices` field); firmware that does not apply falls back to its own default driver and
  a hint is shown under the tab.

## 3. Device page info goes online

- **The "verified" mark is now fetched online** (new `PayloadStatus.kt`): no longer hardcoded in the App,
  but delivered by the server's `payloads.php`; with a cached schema version, a 6-hour TTL and asset-name allowlist validation,
  so the remote side can mark a model as verified at any time.
- Under the "All" filter you can now see every available driver version.

## 4. Faster startup

- **Splash drops from about 3.3 seconds to about 0.4 seconds**. Reason: it used to wait on binder serially (up to 2500ms) and then a fixed
  `delay(800)`; now it is parallel coroutines + windowed waiting (400ms window for separate processes / 1200ms window for parasitic processes).

## 5. Diagnostics (new)

- **Setting "Upload full raw log"**: `late-load` output is no longer truncated by `takeLast(300)` ——
  the crucial fork between `loaded successfully` and `already loaded, skip` was exactly what got cut off, so
  the log could not tell whether the module had loaded at all.
- **After late-load the kernel dmesg verdict section is captured automatically**, making it easy to pin down whether `finit_module` was stopped by
  vermagic / signature / KDP.
- The manager status hint is now **dynamic**: it reports the manager version actually installed instead of hardcoding "v3.2.5 / 32525".

## 6. Server

- `payloads.json` + `payloads.php`: the **remote control plane** for payloads, driver versions and verified status,
  plus aggregated success-rate statistics from run logs (counting only runs that actually attempted).
- `forum.php` + `forum_db.php`: the discussion forum and user system (including admin-side user management).

## 7. Documentation

- `docs/forum-and-admin.md` (forum and admin-side notes)
- `docs/release-v3.4.0.md` (previous release record)
- Pitfall notes (research repo): `KSU模块Manager签名哈希-不要改.md` —— a complete record of this incident's root cause,
  hard-evidence comparison table, verification method, and the **order of investigation** (look at `is_manager` first, then whether the module really loaded).

---

## System requirements

- Model: Samsung Galaxy S24 Ultra China (SM-S9280 / e3q)
- Firmware: S9280ZCS6DZH3 (Android 16)
- Authorization: Shizuku or direct wireless debugging
- Manager: official KernelSU v3.3.0 (32601)

## Artifact verification

- `assets/ksud-dzh3-32601` sha256 first 16 characters: `c437635dd218a6b5`
- Embedded kernel module 404840 B, stamped with the official hash `c371061b…` (0 occurrences of the self-signed hash)
