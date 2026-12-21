# DirtyFrag engine integration plan (alpha line)

> Status: **disproven on real hardware — unusable across the whole S9280 lineup (2026-09-27)**.
> For the verdict and the complete evidence chain, see
> `~/项目/samsung_root_research/02_exploit工程/dirtyfrag-s9280/FEASIBILITY_VERDICT.md`.
> Target channel `alphaN` (engine experiments), distinguished from `betaN` (device-model adaptation).
> Related reference: `~/项目/samsung_root_research/03_参考研究/dirtyfrag/` (**read-only reference**)

## 0x00-1 Measured verdict (read this first)

**DirtyFrag's xfrm-ESP page-cache write primitive is structurally unreachable on S9280; this is not a parameter-tuning problem.**

- Criterion one (the ESP side is exactly right): the kernel trailer rule `padlen + 2 + alen >= elen` predicts
  that blocks with "`desired[14] >= 14` must raise ProtoError" → **31**, and the measured `XfrmInStateProtoError`
  delta is exactly **31**; silent passes were predicted at 62 and measured at 62. ⇒ HMAC/key/IV/layout/authsize=16 are all correct,
  the packet really is decrypted and what comes out is our plaintext — yet the page-cache md5 does not change.
- Criterion two (the send path): with IPsec stripped away, all six send shapes (splice 16B / splice whole page /
  sendfile / vmsplice / MSG_ZEROCOPY ×2) **are copies**.
- Criterion three (device kernel disassembly): `udp_sendpage` goes through `iov_iter_bvec` + `udp_sendmsg` (not
  `ip_append_page`); `__ip_append_data` **has no MSG_SPLICE_PAGES(BIT27) check and
  never calls `skb_append_pagefrags`**, only allocating frag pages itself via `sk_all...pskb` + `sk_pag...fill`
  and then copying. ⇒ page-cache pages can never enter an skb.
- Criterion four (all alternative paths closed): the device kernel's self-reported config (`zcat /proc/config.gz`, a complete 7694-line config)
  ```
  # CONFIG_AF_RXRPC is not set                    ← CVE-2026-43500 无路
  # CONFIG_CRYPTO_USER is not set
  # CONFIG_CRYPTO_USER_API_AEAD is not set        ← Copy Fail(AF_ALG) 无路
  ```
  `nm vmlinux_dzh3.elf | grep -iE 'af_alg|algif|rxrpc'` = 0;
  `/vendor/lib/modules` has no `af_alg.ko`/`algif_aead.ko`;
  on the device `socket(AF_ALG, SOCK_SEQPACKET, 0)` → `EACCES` (SELinux blocks it before the family lookup).
  CZB2 (6.1.128) is identical item by item.

**⇒ All three doors are shut** (ESP page sharing ❌ / RxRPC ❌ / AF_ALG ❌) — this entire class of
"encrypt in place, write the page cache" vulnerabilities is double-sealed on this machine by "kernel config + a half-finished 6.1 backport", and no rewrite gets around it.

Root cause: **`MSG_SPLICE_PAGES` semantics only exist as of Linux 6.5**; the 6.1 UDP send path only copies.
The reference implementation's self-check string reads `SM-S938B / 6.6.98-android15-8-…` (**6.6**), which is consistent with this conclusion.
The kernel developers' objection to the 6.1 PoC on LKML ("6.1 has no MSG_SPLICE_PAGES — are you sure you aren't going through
the RxRPC path?") is exactly about this.

⇒ The original plan in 0x01–0x08 below is kept as a **design record**; the way it lands on S9280 changes to
**"runtime probe + explicit refusal to execute"** (see 0x07).

## 0x00 Why add another engine

The existing GhostLock chain (CVE-2026-43499) is **race-based**: `triggered=0` is the norm, it needs a Shizuku/ADB pairing to
run the payload in the shell domain, root is per-boot only, and the machine is left fragile after a run (unlocking may hang).

DirtyFrag (CVE-2026-43284, xfrm-ESP page-cache write) is a **deterministic** logic bug, and:

| Dimension | GhostLock (existing) | DirtyFrag (new) |
| --- | --- | --- |
| Trigger | Race, probabilistic | Deterministic, no panic on failure |
| Prerequisites | Needs a Shizuku/ADB pairing | **App-level API (IpSecManager), no special permissions needed** |
| Persistence | per-boot, must be re-run manually | Can **auto-restore on boot** (LOCKED_BOOT_COMPLETED) |
| Side effects | Short-term fragile kernel state | **Page-cache corruption** (requires drop_caches / reboot) + loading a permissive LKM |

Their applicability conditions are **mutually independent** (each depends on its own kernel patch state), so this is not a replacement but a **complement**: try DirtyFrag first
and fall back to GhostLock when it is unavailable.

## 0x01 License red lines (important)

The reference repository and its upstreams (`2253845067/DFRoot`, `V4bel/dirtyfrag`, `lsposed/lspromise`,
`polygraphene/DFReroot`, `combeng6th/DirtyInit`) **all have no LICENSE**:

- ❌ Do not put any of their code/artifacts into this repository
- ❌ Do not distribute their APKs/ko files as release artifacts
- ✅ Read-only reference of their **design ideas and interface shapes** only; write every implementation ourselves
- ✅ One-off local feasibility checks may borrow their artifacts, but those never enter the repository or a release

## 0x02 Architecture: engine abstraction

```
rootmy/
  RootViewModel.kt            ← 现有流程编排（保持：Shizuku、固件选择、ksud、遥测都在这层）
  engine/
    RootEngine.kt             ← 接口：probe(): EngineAvailability / run(callbacks): EngineResult
    GhostLockEngine.kt        ← 现有 payload 路径，包成 Engine（行为不变）
    DirtyFragEngine.kt        ← 新引擎（alpha，默认关闭）
  dirtyfrag/
    DfDeviceCheck.kt          ← 启动自检：机型/KMI/6 条路径/SELinux 标签/钩子符号
    DfIpsec.kt                ← IpSecManager 建 UdpEncapsulationSocket + ESP transform
    DfPatch.kt                ← 页缓存块改写（IV 计算、splice、目标 lib 定位）
    DfNative.kt               ← JNI 入口
  boot/
    DfBootReceiver.kt         ← LOCKED_BOOT_COMPLETED / BOOT_COMPLETED 自动恢复
```

Orchestration strategy (`RootViewModel`):

1. `DirtyFragEngine.probe()` → all self-checks pass **and** the switch is on → use it
2. Otherwise / on failure → fall back to `GhostLockEngine` (existing logic unchanged, line for line)
3. The UI shows which engine is currently in use, the self-check report and the failure reason

## 0x03 Required assets (`app/src/main/assets/`)

| Asset | Source | Notes |
| --- | --- | --- |
| `dirtyfrag-android14-6.1.ko` | **Build it ourselves with the DDK** (`ghcr.io/ylarod/ddk-min:android14-6.1`), with a symbol audit against `vmlinux_dzh3.elf` | Written into `/vendor/lib64/libstagefrighthw.so` and then loaded by vendor_modprobe; used for permissive purposes |
| Hook shellcode (two copies: libc / libc++) | **Write it ourselves** (assembly, following the reference's interface shape: patch into `__libc_init` / the ostream sentry) | Resolve symbol offsets from the ELF at runtime; never hard-coded |
| `splicehelper` | Written ourselves | A crash_dump64 trampoline that reads vendor library pages after rewriting them with the CBC primitive |
| ksud | Use our own 3.3.0(32601) | **Three extra arguments are required**: `--stage-from` / `--soft-reboot` / `--ro-partitions` (the reference always passes these three, otherwise argument parsing fails) |

## 0x04 Device gate self-check (implemented ourselves following the reference's DeviceCheck idea)

Everything must pass before starting/running; if any check fails, **refuse to proceed** (avoiding a half-finished patch):

```
机型/KMI     : SM-S9280 / 6.1.145-android14-11-3254743-abS9280ZCS6DZH3 → android14-6.1
必需路径     : /vendor/lib64/libstagefrighthw.so   (vendor_file 标签)
               /apex/com.android.runtime/bin/crash_dump64 (crash_dump_exec 标签)
               /system/lib64/libc.so → apex .../bionic/libc.so   (真身在 APEX)
               /system/lib64/libc++.so   (真文件，非链接)
               /vendor/bin/modprobe → toolbox (applet)
               /system/bin/logcat
钩子符号     : libc: __libc_init ✔   libc++: _ZNSt3__113basic_ostreamIcNS_11char_traitsIcEEE6sentryC1ERS3_ ✔
SELinux      : 期望 Enforcing（干净基线）
```

> Measured on SM-S9280/DZH3 on 2026-09-13: all of the above are satisfied ✔

## 0x05 Settings (disabled by default)

- **DirtyFrag engine (alpha)** — toggle, off by default
- **Auto-restore root on boot** — toggle (supported only by the DirtyFrag engine)
- **Automatically drop_caches after a run** — on by default (clears page-cache corruption)
- A self-check report entry point (About page / Settings page) showing the per-item results from 0x04

## 0x06 Risks and safety constraints

1. **Page-cache corruption**: after a run you must `echo 3 > /proc/sys/vm/drop_caches` or reboot, otherwise system behavior may become abnormal
2. **permissive LKM**: sets SELinux to Permissive, cleared on reboot; the UI must state this explicitly
3. **Read-only partition protection**: never write `/system` (EROFS); use the bind-mount approach (as the reference does)
4. **No adb shell escalation by default**: `--allow-shell` is not passed (consistent with the reference, safety first)

## 0x07 Milestones (alpha line, revised per the measured verdict)

| Version | Content | Acceptance |
| --- | --- | --- |
| `alpha1` | Device self-check page + engine toggle (no actual injection) | ✅ Done (commit `54591be`) |
| `alpha2` | **Runtime feasibility probe** + explicit refusal to execute when unsupported | The probe judges "unreachable" on 6.1 models and refuses to run the chain, without polluting the `/apex`, `/vendor` or `/system` page cache |
| `alpha3` | Offer the engine only when the probe judges it reachable (models with ≥6.5 kernel semantics), falling back to GhostLock on failure | The chain runs only when the probe lets it through; otherwise always GhostLock |

**Design point (the alpha2 probe)**: our own `page_share_probe.c`
(`~/项目/samsung_root_research/02_exploit工程/dirtyfrag-s9280/tools/`),
using plain UDP to decide within a few hundred milliseconds whether "a page-cache page can enter an skb".
Plus one self-calibration: after writing to a controllable test file, **read it back with pread and compare**, separating "the packet was sent successfully" from
"it was really written" (this investigation pinned down the root cause only thanks to these two points).

## 0x08 Resolved / open

1. ~~Final determination of the kernel patch state~~ → **Settled**: the device kernel is indeed unpatched
   (`esp_input` has no shared-frag check, `ip_append_page` has no `SKBFL_SHARED_FRAG` write),
   but **this is irrelevant** — the send path never produces a shared frag, so the primitive is unreachable.
2. We lean toward implementing ksud's three new arguments (`--stage-from` / `--soft-reboot` / `--ro-partitions`) ourselves
   (a licensing issue). **That work has been frozen by this verdict**: the DirtyFrag engine does not ship on S9280,
   and the related ksud patches and LKM are kept only as a research record.
3. GhostLock remains S9280's **only engine** (its former "fallback" role is upgraded to "primary engine").
