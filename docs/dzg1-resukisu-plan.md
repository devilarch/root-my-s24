# DZG1 ReSukiSU solution report

> Report date: 2026-08-22
> Target device: S9280ZCS6DZG1 (China S9280, One UI 8.5, kernel 6.1.145-android14-11-3254743)
> Solution source: https://github.com/ReSukiSU/ReSukiSU (based on SukiSU-Ultra → KernelSU)

---

## 1. What ReSukiSU is

[ReSukiSU](https://github.com/ReSukiSU/ReSukiSU) is a fork of SukiSU-Ultra, an Android kernel-level root solution based on KernelSU. Core features:

- **Fully compatible with the KernelSU UAPI**: `KSU_IOCTL_GET_INFO = _IOR('K', 2, struct ksu_get_info_cmd)` matches official KernelSU, and the `KSU_GET_INFO_FLAG_LATE_LOAD = (1U << 2)` bit definition is identical
- **Supports LKM mode** (loadable kernel module): `KSU` is a `tristate` in `Kconfig`, and selecting `m` compiles it as `kernelsu.ko`
- **Supports late-load**: `kernel/core/init.c` has a `ksu_late_loaded` mechanism that automatically adapts to the late-load scenario when it detects `current->pid != 1`
- **Supports android14-6.1**: the `KMIS` list in `build-all.sh` includes `android14-6.1`, matching the DZG1 kernel version
- **Built-in SuSFS management**: root hiding/anti-detection tooling (backported to kernel 4.3+)
- **Multiple manager support**: the official KernelSU / RKSU / MKSU / SukiSU managers all work
- **Dual hook modes**: Tracepoint Syscall Redirect (GKI 2.0, 5.10+) and Manual Hook (3.4–6.18), compatible with non-GKI kernels

---

## 2. DZG1 current state

### 2.1 Firmware and adaptation

| Item | Status |
|---|---|
| Firmware | S9280ZCS6DZG1 (One UI 8.5), build number 3254743 |
| Kernel | 6.1.145-android14-11-3254743-abS9280ZCS6DZG1 |
| Relationship to DZF2 | Same build number, function symbols fully identical, 3.43% byte difference in the data region |
| Exploit payload | Already adapted (`target.h` + `p0_fingerprint.h`, see `dzg1-target-complete.md`) |
| On-device verification | To be tested (China S9280ZCS6DZG1 device) |

### 2.2 Current root solution

```
CVE-2026-43499 exploit → 临时 root (UMH) → su_daemon → SYS_reboot magic
  → ioctl (_IOR('K', 2, ...)) 验证 → exec ksud-s25u-kdp → 加载官方 KernelSU 模块
```

- su_daemon obtains the KernelSU driver fd via `SYS_reboot(0xDEADBEEF, 0xCAFEBABE, 0, &fd)`
- It verifies `info.flags & (1U<<0)` (LKM) + `(1U<<2)` (LATE_LOAD) with `ioctl(fd, _IOR('K', 2, ...), &info)`
- After verification it execs ksud (the KernelSU daemon, a 4.8MB ELF) to complete late-load

---

## 3. Solution feasibility analysis

### 3.1 Compatibility between ReSukiSU and DZG1

| Check item | DZG1 requirement | ReSukiSU support | Assessment |
|---|---|---|---|
| Kernel version | 6.1.145 (GKI 2.0) | Supports 5.10+ GKI 2.0 | ✅ |
| Kernel series | android14-6.1 | `build-all.sh` includes `android14-6.1` | ✅ |
| LKM loading | Must compile to a .ko for late-load | `KSU` tristate → "m" → `kernelsu.ko` | ✅ |
| late-load mechanism | Recognized via `ksu_late_loaded` | `core/init.c` has complete late-load logic | ✅ |
| UAPI compatibility | `_IOR('K', 2, ...)` + `flags & 4` | `uapi/ksu.h` definitions fully identical | ✅ |
| Architecture | arm64 | Supports arm64-v8a | ✅ |

### 3.2 Impact on existing components

**su_daemon (root helper)**: no changes needed. ReSukiSU's UAPI is fully compatible with the existing `KSU_IOCTL_GET_INFO` and `KSU_GET_INFO_FLAG_LATE_LOAD` checks.

**ksud (daemon)**: the ReSukiSU repository ships a `userspace/ksud/` directory (with ksud sources), or the official KernelSU ksud binary can be used to load ReSukiSU's .ko. The compatibility of the ksud and ReSukiSU kernel-module supercall interface needs verification.

**KernelSU Manager (manager APK)**: ReSukiSU supports multiple managers, so the official KernelSU manager (`me.weishu.kernelsu`) can be used directly without replacement.

### 3.3 Build method

```bash
# 克隆 ReSukiSU 内核模块
git clone https://github.com/ReSukiSU/ReSukiSU

# 准备 DZG1 对应的 GKI 内核源码（三星开源包）
# 需要 android14-6.1 内核源码树 + DZG1 的 defconfig + vmlinux

# 编译 kernelsu.ko
cd kernel
make KDIR=/path/to/android14-6.1/kernel KSU=m
# 产出：kernelsu.ko

# 验证符号（check_symbol 工具）
make check_symbol KDIR=/path/to/android14-6.1/kernel
```

---

## 4. ReSukiSU vs official KernelSU

| Dimension | Official KernelSU | ReSukiSU |
|---|---|---|
| **Upstream** | tiann/KernelSU (mainline) | SukiSU-Ultra → ReSukiSU |
| **LKM module** | Supported (kernelsu.ko) | Supported (kernelsu.ko) |
| **late-load** | Supported | Supported (compatible) |
| **UAPI** | Standard | Compatible (`_IOR('K', 2, ...)` identical) |
| **SuSFS** | Requires an extra build | Built in (with management tooling) |
| **root hiding** | Depends on modules | Works out of the box (SuSFS) |
| **Non-GKI support** | Limited (mostly 5.10+) | Supported (Manual Hook 3.4–6.18) |
| **Manager compatibility** | Official only | Multiple managers (KernelSU/RKSU/MKSU/SukiSU) |
| **Stability** | Mature (mainline) | Newer fork, smaller community |
| **Samsung adaptation** | Verified (multiple S9280 versions) | Has Samsung use cases (rootmygalaxy ecosystem) |

---

## 5. Solution steps

### 5.1 Preparation stage

1. **Obtain the DZG1 GKI kernel source**: download the kernel source package for `S9280ZCS6DZG1` from the Samsung Open Source Center (opensource.samsung.com) and confirm the android14-6.1 branch
2. **Compile the ReSukiSU kernelsu.ko**: use the Samsung kernel source tree as KDIR and compile the ReSukiSU kernel module (`KSU=m`)
3. **Symbol verification**: run the `check_symbol` tool to verify symbol consistency between the .ko and the DZG1 vmlinux
4. **ksud compatibility check**: test whether ReSukiSU's `userspace/ksud` can load the .ko correctly

### 5.2 Integration stage

5. **Replace the existing module**: replace `ksud-selected` in the app (the official KernelSU module loader) with the corresponding ReSukiSU version, or keep the existing ksud and replace only the .ko
6. **Compile the DZG1 payload**: build `cve-2026-43499-app.stable.so` using the already adapted `target.h` + `p0_fingerprint.h`
7. **Build the APK**: `./gradlew :app:assembleDebug` (RootMyS9280)

### 5.3 Verification stage

8. **On-device test**: run it on a China S9280ZCS6DZG1 device and verify the full chain exploit temporary root → ReSukiSU late-load → SuSFS root hiding
9. **Comparative test**: run the official KernelSU module and the ReSukiSU module 5 times each and compare success rate and stability
10. **SuSFS verification**: test root detection evasion (SafetyNet/Play Integrity, Samsung KNOX detection)

---

## 6. Risks and caveats

### 6.1 Known risks

- **ReSukiSU is newer**: compared with official KernelSU (maintained by tiann), ReSukiSU is a fork with a smaller community and limited documentation and issue support
- **ksud compatibility is unverified**: whether the official ksud can load ReSukiSU's .ko correctly must be tested in practice (the supercall interface may error out due to version differences)
- **Samsung GKI kernel patches**: Samsung kernels may contain non-standard patches (KDP, RKP, cfi_clang, etc.) that may affect ReSukiSU's hook modes
- **Future upgrades**: if ReSukiSU stops being maintained, migrating back to official KernelSU requires recompiling

### 6.2 Benefits

- **SuSFS out of the box**: root hiding capability without compiling an extra kernel module (crucial for evading Samsung KNOX detection)
- **Multiple manager compatibility**: users can pick the more familiar KernelSU Manager or the RKSU/MKSU managers
- **Manual Hook fallback**: if Samsung GKI's tracepoint is disabled (intercepted by KDP), it can switch to Manual Hook mode

### 6.3 Caveats

- DZG1 and DZF2 share the same build number and identical symbols, but the DZG1 payload has a dedicated fix (`nfulnl_logger.name` offset `-0x7e`). The ReSukiSU module must be compiled against the DZG1 kernel source (not DZF2's)
- The compiler version should match the clang version used by the Samsung kernel (currently clang 17.0.2)
- The `android14-6.1` configuration in ReSukiSU's `build-all.sh` may default to the AOSP GKI kernel rather than Samsung's modified version, so KDIR must be adjusted manually to point at the Samsung kernel source

---

## 7. Conclusion and recommendation

### 7.1 Feasibility assessment

**Feasible, but medium priority recommended**. ReSukiSU's UAPI compatibility has been confirmed through code audit (`_IOR('K', 2, ...)` and `KSU_GET_INFO_FLAG_LATE_LOAD` are identical), so there is no technical blocker. The main work is build adaptation and on-device verification.

### 7.2 Recommended plan

```
短期（DZG1 真机验证通过前）：
  保持现有官方 KernelSU 方案（ksud-s25u-kdp），先完成 DZG1 exploit 载荷验证
    
中期（DZG1 验证通过后）：
  编译 ReSukiSU kernelsu.ko，在 DZG1 上做 A/B 对比测试
  （官方模块 vs ReSukiSU 模块，各 5 次比较成功率）
    
长期（若 ReSukiSU 稳定且有 SuSFS 需求）：
  迁移到 ReSukiSU 方案，发布更新
```

### 7.3 Key dependencies

| Dependency | Status | How to obtain |
|---|---|---|
| DZG1 kernel source | Samsung Open Source Center (GPL) | opensource.samsung.com |
| ReSukiSU repository | Public on GitHub | Already cloned locally |
| Samsung clang compiler | NDK r29 | Already available |
| check_symbol tool | Bundled with ReSukiSU | Already available |

---

> References:
> - [ReSukiSU GitHub](https://github.com/ReSukiSU/ReSukiSU)
> - [SukiSU-Ultra](https://github.com/SukiSU-Ultra/SukiSU-Ultra)
> - [KernelSU official](https://github.com/tiann/KernelSU)
> - [SuSFS](https://gitlab.com/simonpunk/susfs4ksu)
> - [DZG1 adaptation completion report](dzg1-target-complete.md)
> - Local ReSukiSU repository: `/tmp/resukisu_probe/`
