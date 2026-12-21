# SM-S9380 + Root-My-Galaxy temporary root experience (Coolapk article archive)

> Archive date: 2026-08-22
> Source: shared by a Coolapk user (test notes for SM-S9380 China ZCSCCZG1 / One UI 8.5, written in a teasing "glutton for punishment" tone)
> Value: contains **direct comparative evidence for the BYH7 failure log** (the struct page offset error signature), plus field-tested conclusions such as boot quiet window timing parameters and Shell/App domain differences.

---

## 0. Conclusion

Whether the exploit succeeds hardly depends on luck at all; it depends on one timing parameter (the boot quiet window, see section 5).

## 1. Vulnerability mechanics (CVE-2026-43499 GhostLock)

A use-after-free in the kernel rtmutex, located in `remove_waiter()` in `kernel/locking/rtmutex.c`:

- Normal logic: when removing a waiter, clear the `waiter->task->pi_blocked_on` back-pointer
- Faulty path: uses `current` (the current task) by mistake instead of `waiter->task` (the actual waiter)
- Result: the real waiter task retains a dangling `pi_blocked_on` pointing at a **freed kernel stack** → kernel stack UAF

Construction: three threads (waiter/owner/consumer) build a PI futex chain, and `FUTEX_CMP_REQUEUE_PI` creates a deadlock rollback that hits the faulty cleanup path.

## 2. The complete exploit chain

```
死锁回滚   FUTEX_CMP_REQUEUE_PI 制造 PI 链死锁 → 触发 remove_waiter 错误路径
           → 释放内核栈但留下悬垂 pi_blocked_on
    ↓
栈复用     pselect6 复用刚释放的内核栈
    ↓
伪造 waiter 在复用栈上伪造 rt_mutex_waiter 结构，悬垂指针指向可控数据
    ↓
P0 管道 oracle   用 pipe 页做页级物理内存读写原语
    ↓
泄露 KASLR slide  通过 P0 oracle 读物理内存算出内核随机化基址
    ↓
CFI 改表          改写 misc_fops 等 fops 表的函数指针
    ↓
FOPS 物理读写      更稳定的基于 pipe 的物理读写
    ↓
KernelSU late-load 加载 KernelSU 进内核，临时提权
```

The difficulty concentrates on the "hits" in steps four (P0 oracle), five (KASLR) and seven (FOPS cache gate).

## 3. Firmware profile porting (SM-S9380 China ZCSCCZG1)

The official repository `BuSung-dev/Root-My-Galaxy` only has the Korea build `pa3q-S938NKSUACZF1` and the Hong Kong build `pa3q-S9380ZHUBCZF1`, with **no China ZCSCCZG1**. The July security patch changed kernel instructions, so applying the June profile directly fails.

Porting flow: unpack `boot.img.lz4` → extract vmlinux/kallsyms → derive struct offsets from BTF → correct them one by one against the old firmware profile.

**The key offsets finally confirmed for ZG1** (which directly affect the slab_cache hit of the FOPS physical read/write):

```
STRUCT_PAGE_SIZE              = 0x40
STRUCT_PAGE_COMPOUND_HEAD_OFF = 0x08
STRUCT_SLAB_CACHE_OFF         = 0x08
STRUCT_PAGE_TYPE_OFF          = 0x30
```

> Get any of these four wrong and you get a pile of `dead000000000100` poison values.

## 4. Pitfall: working in the Shell domain ≠ working in the App domain

The privilege-escalation logic works in the Shell domain (running the binary directly over adb) but fails once put inside an App. The reasons:

- Different SELinux contexts
- Different cgroup attribution (affects whether kmalloc lands in the cgroup cache or the normal cache — relevant to matching FOPS's `kmalloc_cgroup_2k_cache`)
- Differences in seccomp filtering

> When porting, the exploit must be verified end-to-end in the App domain, especially the cache-attribution step.

## 5. Key parameter: boot quiet window (timing)

- The write-window concept: pselect returning `ret > 0` means the write window is open; `ret == 0` means it is closed
  - `slide pselect returned ... ret=8` → physical memory can be written
  - `slide pselect returned ... ret=0` → everything afterwards is wasted
- What determines the write window is the wait time after boot, controlled by `APP_MIN_BOOT_UPTIME_SEC` in `preload.c`
  - Starting 60 seconds after boot: during the boot allocator's active period the write window does not open (ret=0, write status=256 ok=0), and it **always fails**
  - Starting 120 seconds after boot: the quiet window, where the write window opens reliably (ret=8, write status=0 ok=1), essentially a one-shot kill
- Measured: lowering 120→60 and rebooting repeatedly for 5 hours produced not a single success; switching back to 120 succeeded on the first reboot

> **Our fusion-s24u `src/preload.c` already uses `APP_MIN_BOOT_UPTIME_SEC = 120`, consistent with the article's conclusion; no change needed.**

## 6. The two "gates"

### P0 oracle gate
Scans the pipe pages for two markers: a write marker `RMG-P0-PIPE` and a verification marker `RMG-P0-ORACLE-GATE` (payload offset `P0_ORACLE_GATE_PAGE_OFF 0xe80`). The ideal hit is `gate_hits==1 && changed_pages==0` → the KASLR slide is read out (log: `slide-kaslr-ok source=physical slide=...`). The hit rate fluctuates, but with the 120-second window in place the overall process is stable.

### FOPS cache gate
From the reclaimed pipe pages, find the target cache whose slab_cache matches: read the slab_cache pointer at the struct page offset `STRUCT_SLAB_CACHE_OFF` and compare it with `kmalloc_pipe_cache`. On this machine the target cache is `0xffffff8001cf4c00` (the 2k cgroup/kmalloc cache), and a hit logs `cache08=ffffff8001cf4c00 match=1`.

**Two typical failures**:

| cache08 value | Meaning | Handling |
|---|---|---|
| `dead000000000100` | SLUB poison value; the page was poisoned | Wrong reclaim state (a timing-window problem) |
| `fffffffe24997a08` | A vmemmap address was read | **Wrong struct page offset** (a profile porting problem) |

> **BYH7 comparison**: in `BYH7_e1q_fail.txt`, `cache08=fffffffe208aac08` and `cache10=fffffffe2919de08` both start with `fffffffe` = **the vmemmap address signature → wrong struct page offset**. Compared against the S9280 success log's `cache08=0000000000000000` + `cache18=ffffff8001cf6800` (normal kernel addresses), this confirms that BYH7 (6.1.99) has a different struct page layout from DZF2 (6.1.145), so the four offsets in section 3 must be checked one by one.

## 7. Stable parameter baseline (preload.c / environment variables)

```
APP_MIN_BOOT_UPTIME_SEC      = 120   开机后等待 120 秒再提权（基础，别改小）
EXPLOIT_ATTEMPTS             = 24    总尝试次数
P0_ATTEMPT_TIMEOUT_SEC       = 45    P0 阶段单次超时
EXPLOIT_ATTEMPT_TIMEOUT_SEC  = 120   单次 exploit 超时
PSELECT_DELAY_USEC           = 20000 基础延迟
```

- There is no need to inflate the retry budget (192/90/240 were tried to no benefit); 24/45/120 is enough, and inflating it only masks timing problems
- The right way to raise the hit rate: guarantee the 120-second window plus a clean boot environment (battery optimization off, airplane mode, fewer background apps), not tweaking kernel delay constants

---

## Relation to our project

1. **BYH7 root-cause correction**: in `RUN_LOG_ANALYSIS.md` the BYH7 failure is refined from "pipe_buffer layout difference" to a **wrong `struct page` field offset** (vmemmap address signature with the `fffffffe` prefix), so the four items such as `STRUCT_PAGE_SIZE=0x40` need to be checked on 6.1.99.
2. **App-domain verification**: the BYH7 test runs in the App domain (Shizuku shell domain), and the article notes that cgroup attribution affects cache matching — BYH7's `selected=0xffffff8001cf7100` (cgroup2k) matching the target cache may also be affected by the App domain, so beyond offsets the runtime environment needs attention too.
3. **Timing parameters**: fusion-s24u is already at `APP_MIN_BOOT_UPTIME_SEC=120`, matching the article; the app side's `EXPLOIT_ATTEMPTS=30` is slightly higher than the article's 24, which is harmless.
4. **New CVE-2026-64560**: the article's author is still experimenting (it triggers kernel crashes) and there is no stable conclusion yet; keep watching.

---

## Acknowledgements (as in the original)

- BuSung-dev / Root-My-Galaxy — the original exploit author and payload repository
- NebuSec / CyberMeowfia — discovery of CVE-2026-43499

---

> Back to [documentation hub](README.md) · [root README](../README.md)
