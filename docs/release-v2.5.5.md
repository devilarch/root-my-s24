# RootMyS24 v2.5.5 Release Notes

> Root without unlocking the bootloader or flashing —— one App is all it takes, a pure-software bypass of Samsung KNOX protection that escalates to root from a physical memory vulnerability in one tap.

## Release highlights (v2.5.5) build 78

- Added support for Hong Kong DZG1 (One UI 8.5) and CZA1 (One UI 8.0, pending testing)
- Wireless debugging is hidden by default because it still has some issues

## Download

- **APK**: `RootMyS24-v2.5.5-release.apk` (v2.5.5, versionCode 78, signer CN=S9280Root)
- **SHA256**: `f7db73d0c377c377bf490fae49a052cef5237c48861d50c8ccb5891d64e3d429`
- **Package name**: `cn.nanoturtle.rootmys9280`
- **System requirements**: Android 11+ (wireless debugging authorization) / Android 8+ (Shizuku authorization)
- **Applies to**: SM-S24 series (S9210 / S9260 / S9280)

> The version number has used three segments since v2.5.1.

### Known issues

- **BYH7 (One UI 7)**: calibrated but pending real-device verification; when a real device cannot reach the root stage it is usually a drifting struct page offset, see [run-log-analysis.md](run-log-analysis.md) for log interpretation
- **Wireless debugging (experimental, hidden by default)**: the port changes every time wireless debugging is toggled; the relevant controls on the home page only appear after the switch is enabled in settings
- **exploit is probabilistic**: just retry after a failure/reboot; during a run it is recommended to turn the screen off to lower the chance of a kernel race
- **Temporary root**: "Start Root" must be run again after every reboot

---

## v2.5.5 Highlights

### 1. Wireless debugging moved to an experimental switch in settings (hidden by default)

Wireless debugging has never been stable, so this release narrows it into an **experimental feature**:

- Settings → "Run" group gains a **"Wireless debugging authorization" switch**, **off (hidden)** by default
- While off, the home page shows only Shizuku authorization and no wireless debugging controls at all (pairing/connect/notification pairing are all hidden)
- Only once enabled does the home page show the wireless debugging radio options and pairing controls
- Turning the switch off while the current authorization mode is wireless debugging automatically falls back to Shizuku and disconnects

### 2. Notification pairing handled by a background Service (no longer interrupts the system settings page)

- New `PairingReplyService`: the notification RemoteInput's PendingIntent points at a Service instead of an Activity —— this avoids jumping back into the App when confirming the pairing code, which used to defocus and close the pairing code page in system settings and stop the pairing service (equivalent to Shizuku's `AdbPairingService`)
- `AdbPairingFlow` always pairs against the loopback address; when the port goes stale (`ConnectException`) it restarts the mDNS search automatically
- `AdbMdns` restores the port validity check: a failed bind to 127.0.0.1 = adbd is listening; success = stale mDNS cache, skip it and do not show the input dialog again
- `AdbPairingClient` tries `127.0.0.1` / `::1` / the mDNS host in turn (Samsung adbd may only listen on the IPv6 wildcard `[::]`)

### 3. Fixed a StackOverflow crash caused by internal recursion in AdbMdns

Inside the nested class `AdbDiscoveryListener`, `onServiceFound/onServiceLost` had the same names as the constructor parameters, so the internal calls resolved to their own methods in Kotlin → infinite recursion. Fix: renamed the constructor parameters to `onServiceDiscovered` etc., removing the name clash.

### 4. Fixed the mDNS resolution failure chain

- fall back to `127.0.0.1` when `resolved.host` is null
- discovery failures now produce a **visible notification** (no longer silent)
- during notification pairing both the first notification (searching) and the second one (enter pairing code) appear correctly

### 5. BYH7 pipe gate v4 payload

`cache_match` is relaxed to accept any non-zero slab_cache, raising the target cache hit rate on One UI 7.

### 6. Support for Hong Kong DZG1 (One UI 8.5) and CZA1 (One UI 8.0, pending testing)

- **Hong Kong DZG1**: new target support (same-generation firmware, kernel 6.1.145)
- **Hong Kong CZA1**: new target support (One UI 8.0, kernel 6.1.128, build 33419968 series), separate payload; **pending real-device verification**

### 7. Wireless debugging notification pairing (introduced in v2.5.2, retained)

- `AdbMdns`: NsdManager auto-discovers `_adb-tls-pairing` / `_adb-tls-connect`
- `AdbPairingFlow`: enter the 6-digit pairing code directly in the notification RemoteInput → pair → connect automatically
- notification permission is actively requested on Android 13+ (v2.5.3)

### 8. Wireless debugging pairing code authorization (introduced in v2.5.1, retained)

TLS + SPAKE2 + PeerInfo public key exchange, with the built-in `libadb.so` (Shizuku 13.6.0, Apache-2.0).

### 9. BYH7 pipe gate v2 payload (introduced in v2.5.1, retained)

`kmalloc_caches` read slot by slot + a 64 page × 16 slabs scan, correcting the `log_payload` offset description `0x176cbb8 → 0x16bad78`.

---

## Usage

1. Install the App, then choose an authorization mode:
   - **Shizuku** (default): launch the Shizuku App and authorize inside it
   - **Wireless debugging** (experimental): after enabling "Wireless debugging authorization" in settings, the home page offers:
     - Notification pairing: enable wireless debugging → tap "Notification pairing" → enter the 6-digit code in the notification shade
     - Pairing code: system "Pair device with pairing code" → in the App enter IP + 37xxx port + 6-digit code
     - Direct connect: in the App enter the IP:port shown by the system (tap allow on the RSA fingerprint on the device the first time)
2. Select your **firmware version** (list view)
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
- Hong Kong DZG1 / CZA1 are new targets; CZA1 is pending real-device verification, if it fails please extract that model's boot image for calibration
- This tool is for study and research only, do not use it for illegal purposes

---

## Changelog

```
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
  + 修正 log_payload 偏移描述 0x176cbb8 → 0x16bad78
  + 版本号改为三段式
v2.5 (2026-08-22)
  + 无线调试 AUTH 授权（内置 ADB 协议客户端，替代 Shizuku）
  + 日志头部机型报告（设备/固件/KNOX 完整信息）
  + 日志导出按机型命名（rootmys9280-<机型>.txt）
  + 日志恢复可见化（恢复提示行 + 写入失败诊断 + 导出兜底）
  + 设置页新增调试选项「自动保存日志」
v2.2 (2026-08-22)
  + 版本选择列表视图（RadioButton）
  + DZG1 专用载荷（修正 nfulnl_logger 偏移 0x16a6547）
  + BYH7 SELINUX enforcing 偏移修复（0x02420440 → 0x02420441）
  + 修复 release 构建收款码丢失（R8 收缩改为静态引用 + keep.xml）
  + RootFlow 页自动申请 Shizuku 权限（幂等）
  + 收款二维码（微信+支付宝）接入关于页
```

---

> Back to [Documentation Center](README.md) · [Root README](../README.md)
