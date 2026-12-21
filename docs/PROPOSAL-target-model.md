# Proposal: move "choose a payload" from per-device cards to kernel lines + automatic detection

> Status: **proposal, not implemented**. The goal is to collapse the current 72 `FirmwareVersion` entries into ~10 kernel-line targets,
> and to change the settings page and about page from "one long scrolling screen" into "3 entry points + sub-pages".

## 1. Why it is bloated today

One `FirmwareVersion` entry = one model + one build + one engine + one ksud + the tested flag.
But only three things actually determine "can it run, and which payload should be used":

1. **Kernel build number** (e.g. `34343818`) — determines whether the 98260 payload applies
2. **Engine** (98260 / 43499) — determines which chain is used
3. **ksud driver** (3.2.5 / 3.3.0) — determines which driver late-load uses

Model names, regions and series are only **aliases**. Today every added userspace update (EZJB/EZJD) and every added device with the same kernel
(S928U1/S921W) requires another entry, so the entry count grows linearly:

| Current state | Count |
|---|---|
| `FirmwareVersion` entries | **72** |
| of which 98260 entries | 6 |
| of which 43499 entries | 66 (heavy duplication of the same payload: S9280DZF2/S9260DZF2/S9210DZF2…) |
| Settings page groups / entries | 7 groups / ~20 items |
| About page groups | device info + 8 FAQ entries + license + forum |

## 2. Target data model

```kotlin
data class Target(
    val kernelLine: String,          // "6.1.162-34343818"
    val kernelBuild: String?,        // "34343818"；null = 按 payload 逐构建定标（43499）
    val payloads: Map<Engine, Payload>,   // 98260: 通用 libtimer；43499: cve-2026-43499-<build>
    val ksud: Map<KsuDriver, String>,
    val devices: List<DeviceAlias>,  // 只用于显示/搜索
    val tested: Boolean,
    val note: String,
)

data class DeviceAlias(val model: String, val region: Region, val builds: List<String>)
```

Estimated after convergence: **~10 targets**

| kernelLine | Coverage |
|---|---|
| 6.1.162-34343818 | EZIF/EZJ1/EZJB/EZJD… of S9280/S928B/S9210/S921E/S921W/S9260/S928U1 |
| 6.1.145-3254743 | DZE2–DZH3 of S9280/S9210/S9260/S928B |
| 6.1.145-33419968 | United States S926U1 DZE2 (standalone p0) |
| 6.1.128-31999054 | CZA1 / CZB2 / CZD2 / CZC1 |
| 6.1.99-30958380 | BYD9 / BYH7 |
| 6.1.75-29543898 | AXK5 / AYB3 |
| 6.6.98 | S25 CZG1 |
| 6.12.x | S26 AZG1 |
| 5.15 / 5.10 | S23 / W23 (port unverified) |

## 3. UI plan

### 3.1 Device page: automatic detection card + collapsible "change model"

```
┌─────────────────────────────────────────────┐
│  当前设备（自动检测）                        │
│  SM-S9280 · S9280ZHU6EZJB                    │
│  kernel 6.1.162-34343818                     │
│  推荐：98260 UAF · 驱动 3.2.5 · 已实测        │
│  载荷：samtimer/libtimer (kernel 34343818)   │
│                                             │
│              [ 开始 Root ]                  │
│  ▸ 高级（改引擎/驱动）                       │
└─────────────────────────────────────────────┘

▸ 换机型 / 手动选择
  按内核线分组（不是按系列）：
  6.1.162 · 34343818   98260   已实测
    └ S9280 / S928B / S921E / S921W / S928U1 …
  6.1.145 · 3254743    43499   已实测
    └ S9280 / S9210 / S9260 / S928B …
  6.1.128 · 31999054   43499   未验证
  6.6.98               43499   未验证
  ▸ 其他内核线（未验证移植，需开启"未经测试的载荷"）
```

- Coverage checks keep using the **kernel build number** (already implemented, see `coversBuild`)
- Build strings only appear inside device aliases and no longer affect the entry count
- The search box supports entering a build number directly (`EZJD` / `34343818`)

### 3.2 Settings page: 3 entry points, home screen ≤ 6 items

| Page | Content |
|---|---|
| **General** | Authorization method (Shizuku/wireless debugging) · auto screen-off · share run log · check for updates |
| **Advanced** (sub-page) | Default engine · default driver · disable KSU modules · SELinux policy · Raw log · enable untested payloads |
| **Diagnostics & About** (sub-page) | Version/build · export logs · installation ID · privacy policy · open-source licenses · debug mode (tap the version 7 times) |

Rule: all one-off/troubleshooting switches move down into "Advanced"; the settings home screen no longer stacks SectionLabels.

### 3.3 About page: one screen of cards + collapsible

```
[图标] RootMyS24   v3.6.4-beta.1 (build 293)
       双引擎临时 root

[检查更新]  [隐私政策]  [开源许可]

▸ 设备与环境（型号/系统/内核/KNOX/管理器版本）
▸ 常见问题（8 条 FAQ → 子页）
▸ 致谢与贡献者（SamTimer / IonStack / Root-My-Galaxy / KernelSU…）
▸ 社群（论坛入口，token 对话框放这里）
```

The full license text moves from the current page to a sub-page (asynchronous loading + retry on failure are retained).

## 4. Migration

1. Keep `FirmwareVersion` as the "alias layer": old entry names map to the new Target (old preferences, old logs and the server manifest keep working)
2. The new UI coexists with the old list for one version; the old list is marked "Classic view" as a fallback
3. The server `payloads.json` structure is unchanged (still delivered per asset); the local Target simply references it

## 5. Implementation order

| Stage | Content | Risk |
|---|---|---|
| 1 | Target model + automatic detection card (top of the device page) | Low (additive, does not touch the old list) |
| 2 | Change-model page grouped by kernel line + search | Medium (UI rearrangement) |
| 3 | Settings page with 3 entry points + Advanced sub-page | Low (pure navigation) |
| 4 | About page consolidation + FAQ sub-page | Low |
| 5 | Remove the old Flat list (keeping the Classic view toggle) | Low |

Recommend doing **1 + 2** first (payload selection is the part that keeps growing); 3/4 can ship in the same version.
