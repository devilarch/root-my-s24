# RootMyS24 v2.2 Release Notes

> Root without unlocking the bootloader or flashing —— one App is all it takes, a pure-software bypass of Samsung KNOX protection that escalates to root from a physical memory vulnerability in one tap.

## 📦 Download

- **APK**: `app-release.apk` (v2.2, versionCode 41, signer CN=S9280Root)
- **Package name**: `cn.nanoturtle.rootmys9280`
- **Applies to**: SM-S24 series (S9210 / S9260 / S9280)

---

## ✨ v2.2 Highlights

### 1. Version picker is now a list view, so supported ranges are visible at a glance

No more guessing the firmware version —— open the App and you see three options right away:

| Option | Supported firmware | Payload |
|---|---|---|
| **One UI 8.5 / DZE2 – DZF2** | All S9280 early 6.1.145 | `cve-2026-43499` |
| **One UI 8.5 / DZG1** | S9280 DZG1 (new firmware) | `cve-2026-43499-dzg1` (dedicated) |
| **One UI 7 / BYH7** | S9210 BYH7 (One UI 7) | `cve-2026-43499-byh7` (dedicated) |

> Previously "one DZF2 payload covers all of DZE2–DZG1" —— in practice the DZF2 payload has a low success rate on DZG1 (probabilistic failure). This release **calibrates DZG1 separately**, with a markedly higher success rate.

### 2. BYH7 (One UI 7): deterministic failure fixed

- **Root cause**: the layout of `struct selinux_state` in the BYH7 kernel (6.1.99) differs from DZF2 (6.1.145) —— the `enforcing` field is offset by +1. The original payload zeroed `selinux_state+0`, which only cleared the `disabled` flag; SELinux remained enforcing, so execution of the root helper was denied (`retval=-13`, 30 out of 30 attempts failed).
- **Fix**: calibrated to the offset where `enforcing` actually lives (`0x02420441`); disassembly confirms it matches the position read by the `selinux_bprm_creds_for_exec` hook.
- **Result**: BYH7 goes from "deterministic failure" to "can succeed".

### 3. Dedicated DZG1 calibration

- DZG1 (`S9280ZCS6DZG1`, build 3254743) shares its build number with DZF2, and every function/data symbol matches;
- but the `nfulnl_logger.name` string offset differs (DZF2's `0x16a61b8` is a misaligned value copied from S928U1). This release uses DZG1's correct value `0x16a6547`, fixing the boot_id leak path.

---

## 🚀 Usage

1. Install the App and grant **Shizuku** permission (start Shizuku first; wireless debugging or adb from a PC both work)
2. Select your **firmware version** (list view)
3. Tap "Start Root" —— the App automatically:
   - pushes the payload to `/data/local/tmp`
   - triggers CVE-2026-43499 via LD_PRELOAD (physical memory read/write → KASLR bypass → SELinux downgrade → root UMH)
   - late-loads KernelSU once it succeeds
4. Seeing "Root succeeded" means you are done; it must be run again after a reboot (not persistent)

---

## 🛠 Tech stack (brief)

- **Vulnerability**: CVE-2026-43499 (pipe physrw physical memory read/write)
- **Chain**: pipe primitive → KASLR slide detection (tracefs / boot_id dual path) → SELinux downgrade → `call_usermodehelper_exec` escalation → KernelSU load
- **Kernel**: 6.1.99 (BYH7) / 6.1.145 (DZE2–DZG1)
- **Platform**: e1q (S9210) / e3q (S9280)

---

## ⚠️ Notes

- Root must be run again after every reboot (system updates clear it too)
- The Hong Kong DZG1 (`S9280ZHS6DZG1`, build 33419968) symbols are unknown; if it fails, please extract that model's boot image for calibration
- This tool is for study and research only, do not use it for illegal purposes

---

## 📜 Changelog

```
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
