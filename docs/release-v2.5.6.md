# RootMyS24 v2.5.6 Release Notes

> Root without unlocking the bootloader or flashing —— one App is all it takes, a pure-software bypass of Samsung KNOX protection that escalates to root from a physical memory vulnerability in one tap.

## Release highlights (v2.5.6) build 89

- Firmware versions grouped by region: **China / Hong Kong / Taiwan (reserved)**
- **DZG1 dedicated option disabled**: the DZG1 payload crashed silently early on real devices, and since it shares a build number with DZF2, the DZF2 payload is used directly
- BYH7 pipe gate v6 (slide=0 defense + CFI-triggered retry 5 times)

## Download

- **APK**: `RootMyS24-v2.5.6-release.apk` (v2.5.6, versionCode 89, signer CN=S9280Root)
- **SHA256**: `371e9a0c2baa5515623f0d17186f4819016bad042f545627e488b5d4da96a162`
- **Package name**: `cn.nanoturtle.rootmys9280`
- **System requirements**: Android 11+ (wireless debugging authorization) / Android 8+ (Shizuku authorization)
- **Applies to**: SM-S24 series (S9210 / S9260 / S9280)

> The version number has used three segments since v2.5.1.

### Known issues

- **BYH7 (One UI 7)**: pipe gate v6 is in place, still awaiting real-device confirmation of the root stage
- **Taiwan**: reserved (pending support), greyed out and unselectable on the selection page
- **exploit is probabilistic**: just retry after a failure/reboot; during a run it is recommended to turn the screen off to lower the chance of a kernel race
- **Temporary root**: "Start Root" must be run again after every reboot

---

## v2.5.6 Highlights

### 1. Firmware versions grouped by region (China / Hong Kong / Taiwan reserved)

The version selection page groups entries by region to avoid confusion:

| Region | Version | Payload | Range |
|---|---|---|---|
| **China** | DZF2 | `cve-2026-43499` | DZE2–DZG1 |
| **China** | BYH7 | `cve-2026-43499-byh7` | BYH7 |
| **Hong Kong** | DZE2 | `cve-2026-43499-dze2` (separate payload) | DZE2–DZG1 |
| **Hong Kong** | CZA1 | `cve-2026-43499-cza1` | CZA1 |
| **Taiwan** | Reserved | — | Pending support |

- The Hong Kong DZE2 range matches China (DZE2–DZG1), but its payload **stays separate**: Hong Kong DZE2 has `kmalloc_caches=0x176c6f8` versus `0x176cbb8` for China, so the DZF2 payload cannot be used
- The version cards on the main screen show a "region · version" prefix so the current selection is obvious at a glance
- Taiwan is a reserved placeholder (greyed out, unselectable); supporting it later only requires adding the enum and payload back

### 2. DZG1 dedicated option disabled

- The DZG1 payload crashes silently early in startup on real devices (the App side shows "failed: null", the exploit vanishes after slide-kaslr-ok with no stderr, and the second run crashes even earlier, showing residual-contamination characteristics)
- DZG1 and DZF2 share build number 3254743 with identical function symbols, so DZG1 devices are covered directly by the DZF2 payload
- Users with a persisted DZG1 selection are rolled back to DZF2 automatically

### 3. BYH7 pipe gate v6 payload

- slide=0 defense: avoids a misjudgement when the KASLR slide is 0
- CFI-triggered retry 5 times: raises the hit rate on One UI 7 targets

---

## Usage

1. Install the App, then choose an authorization mode:
   - **Shizuku** (default): launch the Shizuku App and authorize inside it
   - **Wireless debugging** (experimental): after enabling "Wireless debugging authorization" in settings, the home page offers:
     - Notification pairing: enable wireless debugging → tap "Notification pairing" → enter the 6-digit code in the notification shade
     - Pairing code: system "Pair device with pairing code" → in the App enter IP + 37xxx port + 6-digit code
     - Direct connect: in the App enter the IP:port shown by the system (tap allow on the RSA fingerprint on the device the first time)
2. Select your **firmware version** (region-grouped list)
3. Tap "Start Root" —— the App pushes the payload automatically → LD_PRELOAD triggers CVE-2026-43499 → physical memory read/write → KASLR bypass → SELinux downgrade → root UMH → KernelSU late-load
4. Seeing "Root succeeded" means you are done; it must be run again after a reboot (not persistent)

---

## Tech stack (brief)

- **Vulnerability**: CVE-2026-43499 (pipe physrw physical memory read/write)
- **Chain**: pipe primitive → KASLR slide detection (tracefs / boot_id dual path) → SELinux downgrade → `call_usermodehelper_exec` escalation → KernelSU load
- **Kernel**: 6.1.99 (BYH7) / 6.1.128 (CZA1) / 6.1.145 (DZE2–DZG1)
- **Platform**: e1q (S9210) / e3q (S9280)
- **Authorization**: Shizuku binder / wireless debugging ADB protocol (experimental, controlled by the settings switch)

---

## Notes

- Root must be run again after every reboot (system updates clear it too)
- Wireless debugging is experimental and hidden by default; the port changes every time it is toggled
- Taiwan is reserved and pending support; for DZG1 devices please choose "China DZF2"
- This tool is for study and research only, do not use it for illegal purposes

---

## Changelog

```
v2.5.6 (2026-08-23, versionCode 89)
  + 固件版本按地区分组（国行/港版/台版预留）
  + 禁用 DZG1 独立选项（DZG1 直接走 DZF2 载荷，同构建号 3254743）
  + BYH7 pipe gate v6（slide=0 防御 + CFI 触发重试 5 次）
v2.5.5 (2026-08-22, versionCode 78)
  + 无线调试改为设置页实验性开关（默认隐藏，开启后主页才显示控件）
  + 通知配对改 PairingReplyService 后台处理（不打断系统设置配对码页面）
  + AdbMdns 端口有效性检查（跳过过期 mDNS 缓存）+ IPv6 回环连接尝试
  + 修复 AdbMdns 内部类方法自我递归导致 StackOverflow 闪退
  + mDNS resolved.host null fallback + 发现失败可见通知
  + BYH7 pipe gate v4（cache_match 放宽接受任何非零 slab_cache）
  + 港版 DZG1（One UI 8.5）与 CZA1（One UI 8.0, kernel 6.1.128，待测）适配
  + KernelSU late-load unshare EPERM fallback（新 root helper, md5 1a79f8b4）
  + ADB 通道关闭握手与队列 NPE 修复（CLSE 双向关闭，EOF 判定改由 exitCode）
v2.5.4 (2026-08-22)
  + 修复 mDNS 过滤条件过严导致第二条通知（输入配对码）不出现
  + 去掉 isLocal / isPortBusy 硬性过滤（服务类型 _adb-tls-pairing 足够唯一）
  + resolve 失败自动重试（最多 5 次，间隔 800ms），日志级别 V→I
v2.5.3 (2026-08-22)
  + 修复通知发不出（Android 13+ 通知权限检查与请求，引导拒绝用户去系统设置开启）
  + 所有通知异常从静默吞掉改为 Log.w 输出
v2.5.2 (2026-08-22)
  + 无线调试通知配对（NsdManager 自动发现 + RemoteInput 通知输入配对码）
  + AuthCard 新增「通知配对」按钮（Android 11+，旧系统回退手动输入）
v2.5.1 (2026-08-22)
  + 无线调试配对码授权（TLS + SPAKE2 + libadb.so，免弹窗）
  + BYH7 pipe gate v2 载荷（kmalloc_caches 逐槽位 + 64 页 × 16 slabs 扫描）
```

---

> Back to [Documentation Center](README.md) · [Root README](../README.md)
