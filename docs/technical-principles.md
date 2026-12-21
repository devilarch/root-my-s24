# RootMyS24 Technical Principles

> The technical backing for users and developers: why this app can root without unlocking the bootloader, what each step is doing, and what the risks are.
> The complete research notes (vulnerability cause, exploit-chain source comparison, protection bypass details) are in the research repository
> [VULNERABILITY_ANALYSIS.md](https://github.com/NanoTurtle1145/samsung-root-research/blob/main/VULNERABILITY_ANALYSIS.md).

## The principle in one sentence

Exploit the kernel vulnerability **CVE-2026-43499** (a kernel-stack use-after-free in rtmutex) to gain arbitrary physical memory read/write, then in order complete the KASLR bypass, the SELinux downgrade and the execution of the helper program as root, and finally load the KernelSU driver to achieve temporary root. The bootloader is never touched and the KNOX e-fuse is never burned.

## What the vulnerability is

`remove_waiter()` in `kernel/locking/rtmutex.c` has a faulty cleanup path: it is supposed to clear the `pi_blocked_on` back-pointer of the real waiter, but it clears the current runner instead. As a result a dangling pointer to an **already-freed kernel stack** is left on the waiter's `task_struct` — a kernel-stack UAF.

How it is triggered: three threads use `FUTEX_CMP_REQUEUE_PI` to build a deadlock rollback on a priority-inheritance chain, forcing the kernel onto the faulty path.

## What happens after you tap "Start Root" in the app

```
[1] 推送载荷        exploit/root helper/ksud 三件套写入 /data/local/tmp
[2] 触发漏洞        LD_PRELOAD 注入 /system/bin/sh，三线程构造 PI 链死锁回滚
[3] 栈复用          pselect6 复用被释放的内核栈，栈上伪造 rt_mutex_waiter
[4] KASLR 恢复      tracefs 事件泄露内核地址（或物理指纹扫描兜底）
[5] CFI 改表        改写 ashmem 的 fops 函数指针 → 获得稳定内核读写原语
[6] SELinux 降级    物理写清零 selinux_state.enforcing
[7] root 执行       workqueue 注入 call_usermodehelper → root 运行辅助程序
[8] KernelSU 加载   ksud late-load 把 KernelSU 驱动加载进内核
```

## Why the bootloader does not need unlocking

Unlocking the BL requires flashing the device and changing the state of the root of trust; this project takes the route of a **runtime exploit**: the kernel is the same on every boot, and the vulnerability window is only open for a while after boot (the boot quiet window), so once the window is past you just reboot. Therefore the bootloader stays locked, the KNOX e-fuse stays 0 and `verifiedbootstate` stays green.

## Why root is temporary

The exploit modifies no persistent partition — not a single byte of the kernel, system or vendor partition changes. The KernelSU driver is injected at runtime (late-load) and disappears after a reboot. That is also the point of the security research: run the app once after every reboot to load it again, and the device can return to its "no root, original state" at any time.

## Risk notes

- **Probabilistic success**: the vulnerability window is a race, so several attempts may be needed (the app retries automatically for 30 rounds by default)
- **Crash risk**: a kernel-level race can trigger a panic reboot (logs are already written to disk in real time and are recovered automatically after the reboot)
- **Do not upgrade the system**: new firmware fixes this vulnerability, and this tool stops working after the upgrade
- For learning, research and maintenance of your own device only; do not use it for illegal purposes

## Source code for each stage

| Stage | Source (research repo `02_exploit工程/fusion-s24u/src/`) |
|---|---|
| Payload supervision and retry | `preload.c` |
| Physical read/write primitives / cache gate | `pipe.c` |
| pselect stack reuse / CFI table patching | `fops.c` |
| KASLR slide recovery | `slide.c` |
| SELinux downgrade / workqueue injection / root execution | `root.c` |
| root daemon | `su_daemon.c` |
| Per-firmware symbol offsets | `targets/<目标>/target.h` |

## Further reading

- Research repository: [samsung-root-research](https://github.com/NanoTurtle1145/samsung-root-research)
  - [VULNERABILITY_ANALYSIS.md](https://github.com/NanoTurtle1145/samsung-root-research/blob/main/VULNERABILITY_ANALYSIS.md) (analysis of the vulnerability principle)
  - [RUN_LOG_ANALYSIS.md](https://github.com/NanoTurtle1145/samsung-root-research/blob/main/RUN_LOG_ANALYSIS.md) (reading success/failure logs)
- Vulnerability research source: [CVE-2026-43499](https://github.com/IonStack/CVE-2026-43499) (IonStack / NebuSec)

---

> Back to [documentation hub](README.md) · [root README](../README.md)
