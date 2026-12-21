# Run-log analysis: S9280 DZF2 success vs OneUI7 BYH7 failure

> Analysis date: 2026-08-22
> Raw logs: `07_发布物/run_logs/` (S9280_DZF2_success.txt / BYH7_e1q_fail.txt)
> Bottom line first: S9280 DZF2 passes end-to-end verification (success on attempt 2/30); the BYH7 failure point is **the `anon_pipe_buf_ops` signature match inside the pipe page (cache gate)** — the `pipe_buffer` struct layout differs from DZF2, so the struct offsets need to be checked against the 6.1.99 BTF.

---

## 1. S9280 DZF2 success log (baseline)

Device: SM-S9280 China, `S9280ZCS6DZF2`, kernel 6.1.145-android14-11-3254743
Result: **success on attempt 2/30**, running all the way to KernelSU late-load exit=0

### 1.1 Success path (line by line against the ADAPTATION_GUIDE stage map)

```
[+] preload supervisor pid=12953 attempts=30 base_delay=20000 p0_timeout=45 timeout=120
[+] exploit attempt=1/30 pid=18763 delay=50000 p0_offset=scan
    → slide-kaslr-ok source=tracefs slide=000a0000
    → pipe page / mm leak 正常
    → app fops slide attempt=1/1 triggered=0 verified=0   ← 概率性竞态失败（正常）
[-] exploit attempt=1/30 failed status=1

[+] exploit attempt=2/30 pid=29171 delay=50000 p0_offset=0xa0000
    → slide-kaslr-ok source=forced（复用 attempt1 的 KASLR 结果）
    → [*] mm leaked=ffffff8a6b6dc400 object_index=17
    → [*] S928 bank bucket=17 lock=0x52a0 task=0x1000 mode=0
    → [*] sk_buff reclaim sends=16/16 mode=0
    → [*] kernel page prepare mode=0 attempt=1/2 elapsed_ms=9483
    → [*] stage=verifying-kernel-access
    → [*] cfi write ret=35 / cfi read ret=35            ← CFI 验证通过
    → [*] pipe caches normal1k/2k cgroup1k/2k selected=cgroup2k 0xffffff8001cf7100
    → [*] pipe page idx=0 ... cache18=0xffffff8001cf6800 type=ffffffff match=1  ← 特征匹配
    → [*] phys step pipe probe found=1 pipebuf=... idx=90
    → [*] phys step probed read/write done ok=1
    → [*] root direct start uid=2000 fd=3
    → [*] root umh queued wq=... work=... writes=1/1/1/1/1
    → [*] root umh result wake=1 complete=1 retval=0 socket=1   ← ★ root 成功
    → [+] pipe physrw pid=29171 done=1 root=1 rw64=1/1 uid=2000->0
    → [+] stability keeper pid=10314 retaining reclaimed kernel pages
    → [+] exploit completed attempt=2/30
✔ 临时 root 已获得！
ksud late-load: exit=0 → KernelSU 驱动已加载
```

### 1.2 Key findings

1. **The first failure is a race, not a misconfiguration**: attempt 1's `app fops slide triggered=0` is a probabilistic race failure, and the KASLR result (slide=0xa0000) is reused on attempt 2 (`source=forced`); this is by-design behavior, not a problem.
2. **S9280's pipe-page signature**: `cache18=0xffffff8001cf6800` (the normal2k address among the pipe caches), `cache10=dead000000000122` (poison value), `type=ffffffff`, `match=1` — this signature is used to locate the `pipe_buffer` array within the 4K page.
3. **Bank location from the mm leak**: `object_index=17` → `S928 bank bucket=17 lock=0x52a0`, matching the bank configuration in `target.h`.
4. **The root stage completes fully**: workqueue injection (`writes=1/1/1/1/1`) → UMH result `retval=0 socket=1` → `uid=2000->0`, with **no worklist race panic** (the automatic screen-off during the run is in effect).

---

## 2. OneUI7 BYH7 failure log (for comparison)

Device: SM-S9210 China, `S9210ZCU4BYH7`, kernel 6.1.99-android14-11-2370239
Result: attempt 1 fails on the race; attempt 2 gets past CFI but **fails the pipe-page cache gate**, so root is not obtained

### 2.1 Failure path

```
[+] exploit attempt=1/30 pid=15135 p0_offset=scan
    → slide-kaslr-ok source=tracefs slide=00000000
    → app fops slide triggered=0 verified=0   ← 竞态失败（正常）
[-] exploit attempt=1/30 failed

[+] exploit attempt=2/30 pid=24149 p0_offset=0x0
    → slide-kaslr-ok source=forced
    → [*] mm leaked=... object_index=28
    → [-] S928 lock bucket rejected=28 max=27 mode=0   ← 注意：object_index 超界被拒
    → [-] prepare_kernel_page retry 1/2
    → [*] mm leaked=... object_index=5 → S928 bank bucket=5 lock=0x22a0
    → [*] kernel page prepare attempt=2/2 elapsed_ms=6373
    → [*] stage=verifying-kernel-access
    → [*] cfi write ret=35 / cfi read ret=35          ← CFI 通过（与 DZF2 相同）
    → [*] pipe caches ... selected=0xffffff8001cf7100
    → [*] pipe page idx=0..7 cache08/cache18 均非预期，type=ffffff7f/ffffffff match=0
    → [-] phys step cache gate failed slab=0000000000000000 want=0xffffff8001cf7100
    → [*] app fops slide attempt=1/1 triggered=1 verified=0 step=8
[-] exploit attempt=2/30 failed status=1
```

### 2.2 Locating the root cause

**The failure point is the `pipe_buffer` signature match inside the pipe page, not the CFI/root stage**:

| Checkpoint | S9280 (6.1.145) | BYH7 (6.1.99) | Verdict |
|---|---|---|---|
| KASLR slide | 0xa0000 | 0x0 | Normal (0 is legal) |
| CFI write/read | ret=35 | ret=35 | **Identical on both** |
| pipe caches selected | cgroup2k 0xffffff8001cf7100 | same | Identical |
| pipe page idx=0 cache18 | 0xffffff8001cf6800 (=normal2k) | 0x0 | **BYH7 does not match** |
| pipe page idx=0 cache10 | dead000000000122 (poison) | fffffffe... garbage | **BYH7 reads the wrong offset** |
| pipe page idx=0 type | ffffffff (match=1) | ffffffff (match=0) | **None of the 8 idx values scanned in the BYH7 page match** |

**Core judgement**: the **in-page field offsets and array stride of the `pipe_buffer` struct differ from DZF2** (6.1.99 vs 6.1.145); the exploit reads BYH7's pipe page using DZF2's layout and treats unrelated memory as `cache18`/`cache10`, so the signature match fails. This agrees with the prediction in section 5 of `byh7-target-complete.md` ("the struct layout may differ between 6.1.99 and 6.1.145; if the device cannot reach the corresponding stage, check the BTF layout first").

**Secondary point**: on attempt 2 the first `mm leaked object_index=28` is out of range (`max=27`) and rejected, showing that BYH7's mm allocation layout differs slightly from DZF2 (possibly that allocation just happened to land in a higher-order slab); after the retry, `object_index=5` is normal. This is a soft difference that a retry can bypass.

### 2.3 Root-cause correction (2026-08-22, cross-checked against the SM-S9380 porting experience)

**A more precise diagnosis: a wrong `struct page` field offset (a vmemmap address signature), rather than a vague pipe_buffer layout issue.**

The SM-S9380 experience (`03_参考研究/SM-S9380_RMG_root_experience.md` §6) gives the FOPS cache gate failure criteria:

> Failure pattern 2: `cache08=fffffffe24997a08` — a **vmemmap address** was read, meaning the struct page offset is miscalculated.

Against the BYH7 failure log:

```
[*] pipe page idx=0 page=ffffff889bb38000 head=fffffffe226ece00
    cache08=fffffffe208aac08 cache10=fffffffe2919de08 cache18=0 cache20=0 type=ffffff7f match=0
```

- `cache08=fffffffe208aac08` and `cache10=fffffffe2919de08` both start with **`fffffffe` = vmemmap region addresses** → the struct page field offset is read wrong (vmemmap contents are treated as a slab_cache pointer)
- S9280 success for comparison: `cache08=0000000000000000`, `cache18=ffffff8001cf6800` (normal kernel addresses) → the offsets are correct

**The four offsets to verify** (from the SM-S9380 ZG1 porting conclusions; BYH7/6.1.99 needs separate confirmation):

```
STRUCT_PAGE_SIZE              = 0x40
STRUCT_PAGE_COMPOUND_HEAD_OFF = 0x08
STRUCT_SLAB_CACHE_OFF         = 0x18
STRUCT_PAGE_TYPE_OFF          = 0x30
```

> **Note (2026-08-22 disassembly verification)**: among the offsets above, `STRUCT_SLAB_CACHE_OFF` has been confirmed by disassembly to be **the same on BYH7 and DZF2 (both 0x18, not the 0x08 of SM-S9380 ZG1)** — the instruction writing `page->slab_cache` in `new_slab` is exactly the same in both kernels (`str x19, [x20, #0x18]`), and the sets of struct page offsets accessed by `new_slab`/`__slab_free` are nearly identical. SM-S9380 is a different platform (pa3q) on a different kernel version, so its offsets cannot be applied to BYH7 directly.

### 2.4 Further root-cause correction (after disassembly verification, 2026-08-22)

**BYH7's failure is not a struct page offset error but a pipe-page reclaim-state problem: the pipe page is not in a SLUB slab cache.**

Disassembly evidence: the instruction writing `page->slab_cache` in `new_slab` is identical on DZF2 and BYH7 (`str x19, [x20, #0x18]`), so the struct page layout is the same.

Log evidence (the key part):
- **BYH7 failure**: `cache08=fffffffe208aac08 cache10=fffffffe2919de08 cache18=0 type=ffffff7f match=0`
  - `cache08/cache10` start with `fffffffe` = **vmemmap region addresses** (the struct page array lives in vmemmap) → this is the signature of **buddy free-list pointers** (struct page addresses of adjacent pages on free_list)
  - `cache18=0` = the page's **slab_cache field is empty** → the page has been released back to the buddy system and is **not in any kmalloc cache**
- **S9280 success**: `cache08=0 cache10=dead000000000122 cache18=ffffff8001cf6800 type=ffffffff match=1`
  - `cache10=dead000000000122` = the SLUB poison value (CONFIG_SLUB_DEBUG fill)
  - `cache18=normal2k cache address` = the page is a SLUB slab page ✓

**Conclusion**: BYH7's pipe page, once released, returns to the buddy free list (or never enters the target kmalloc-2k cache), so the exploit finds no slab_cache match inside the pipe page → cache gate failure. This is not a wrong offset constant but a **pipe page reclaim/allocation path that differs from DZF2** (possible causes: a different pipe capacity → the pipe_buffer array lands in a different kmalloc bucket; or a difference in reclaim timing/allocator behavior; or a difference in cgroup cache attribution).

**Additional observation**: on BYH7 attempt 2, the first `mm leaked object_index=28` is out of range (max=27) and rejected, then `object_index=5` succeeds on retry — 6.1.99's mm allocation layout differs subtly from 6.1.145 (different slab bucket positions), but this is not fatal (a retry can bypass it).

**Directions for further verification** (in priority order):
1. Check which bucket BYH7's `pipe_buffer` array actually lands in: whether configuration such as `pipe-buffer-max` or the default pipe capacity (`PIPE_DEF_BUFFERS`) differs → whether the pipe_buffer array size (32×64B=2KB) still lands in kmalloc-2k
2. Check whether BYH7 enables `CONFIG_SLUB_DEBUG`/poison (the log shows S9280 has poison values while BYH7's page does not) → reclaim/allocation path differences
3. Compare the actual allocation size of `kcalloc(pipe_bufs, sizeof(struct pipe_buffer))` inside `alloc_pipe_info` (pipe initialization) on both kernels

> **Conclusions already verified by disassembly** (2026-08-22):
> - `STRUCT_SLAB_CACHE_OFF=0x18` is identical in both kernels (the instruction writing `page->slab_cache` in `new_slab`, `str x19, [x20, #0x18]`, is the same)
> - The sets of struct page offsets accessed by `new_slab`/`__slab_free` are identical, so the struct page layout is the same
> - The instruction sequences allocating the pipe_buffer array in `alloc_pipe_info` are identical (the pipe_buffer size is the same)
> - The kmalloc_caches addresses (normal1k/2k, cgroup1k/2k) are exactly the same in both kernels
> - **Struct page offsets and pipe allocation path differences are ruled out**, leaving the pipe-page reclaim state as the diagnosis (the page returns to buddy rather than to a SLUB slab)

**Additional factor**: the SM-S9380 experience also flags a **Shell domain vs App domain difference** (cgroup attribution affects whether kmalloc lands in the cgroup or the normal cache, which relates to FOPS's `kmalloc_cgroup_2k_cache` match). The BYH7 test runs in the App domain (Shizuku), so beyond offsets, the runtime environment's effect on cache attribution also needs consideration.

---

## 3. Recommended next steps

1. **The BYH7 investigation has narrowed** (2026-08-22): disassembly verification ruled out three suspects — struct page offsets (`0x18` matches), the pipe allocation path (`alloc_pipe_info` matches) and kmalloc_caches (addresses match). **The main remaining suspect is the pipe-page reclaim state** — BYH7's pipe page is back on the buddy free list (cache08/10 = vmemmap list pointers, cache18=0), whereas S9280's pipe page is a SLUB slab page (cache18=normal2k).
2. **Prioritize measuring pipe reclaim on hardware**: on a real BYH7 device (or by comparison with a successful S9280 run), observe whether the drain/reclaim before the `pipe page` scan actually leaves the pipe_buffer array page in SLUB. Temporarily raising `PIPE_DRAIN/PIPE_RECLAIM` or changing `sk_buff reclaim sends` can show whether the page state changes.
3. **Backup direction**: if the pipe reclaim state really differs on 6.1.99 (e.g. a CONFIG_SLUB_DEBUG difference gives poison different semantics), consider adjusting `PIPE_DRAIN_SLABS/PIPE_RECLAIM_SLABS` or the pipe-page scan logic in BYH7's target.h (loosening the candidate match in `pipe_reclaim_cache_gate`).
4. **App-domain verification**: the SM-S9380 experience notes that the Shell domain ≠ the App domain (cgroup attribution affects kmalloc cache matching), so after fixing BYH7 it must be verified end-to-end in the App domain (Shizuku).
5. **Timing**: keep `APP_MIN_BOOT_UPTIME_SEC=120` (already in place); do not lower it (SM-S9380 measurements show 60 seconds always fails).

---

## 4. Reproduction and verification commands

```sh
# 反查 pipe_buffer 布局（BYH7 ELF）
llvm-nm vmlinux_byh7.elf | grep -E "pipe_buf|anon_pipe_buf_ops"
llvm-objdump -d --start-address=<pipe_fcntl 附近> vmlinux_byh7.elf | grep -A20 "pipe_buffer"

# 设备复测（装 App 后熄屏运行，重启后导出日志）
# 期望日志关键行（成功）：
#   [*] pipe page idx=0 ... match=1
#   [*] root umh result wake=1 complete=1 retval=0 socket=1
```

---

> Back to [documentation hub](README.md) · [root README](../README.md)
