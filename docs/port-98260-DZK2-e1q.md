# DZK2 calibration record (SM-S9210 / e1q)

Target device: SM-S9210 China (e1q)
Firmware: `S9210ZCS6DZK2` (released 2026-12-01, security patch 2026-10-05, BL version 6)
Kernel: `6.1.145-android14-11-3254743-abS9210ZCS6DZK2`
Kernel Image SHA-256: `756212305e70c7d8b255fedb57e91f2bfda525a9279f1223b67651ef94734153`
Kernel Image size: 38,005,248 B
CVE: CVE-2026-98260

## Relationship to DZJ3

Same LTS (6.1.145) and same kernel changelist (3254743), but the **images are not the same**:

| | DZJ3 | DZK2 |
|---|---|---|
| Image SHA-256 | `ab5fff43ac00…385a99` | `756212305e70…734153` |
| kallsyms symbol count | 107,299 | 107,303 |
| `.text` code addresses | baseline | key points shifted (see below) |
| `.data` static symbols | baseline | **completely identical** |

Conclusion: Samsung added about 0xBC bytes of code in the early part of `.text`, and `.data` start-page alignment absorbed that growth, so the data-section symbols and struct layouts are all unchanged.

## Comparison results

Static data symbols (double-checked against BTF and symtab), all identical, no changes needed:

```
selinux_state        0xffffffc00a521588
panic_on_warn        0xffffffc00a23ae08
system_unbound_wq    0xffffffc00a23ae60
creds_fast_hash      0xffffffc00a5a5c90
root_user            0xffffffc00a260c80
init_user_ns         0xffffffc00a2609f0
init_ucounts         0xffffffc00a262458
init_groups          0xffffffc00a261fa0
anon_pipe_buf_ops    0xffffffc009219d90
```

Code addresses (updated this round):

| Constant | DZJ3 | DZK2 | Change |
|---|---|---|---|
| `STATIC_TIMER_SITE` / `TIMER_SITE_LOW21` | `0x193464` | `0x193520` | +0xBC |
| `CRED_SITE_STATIC` | `0xe509c` | `0xe5158` | +0xBC |
| `TASK_SITE_STATIC` / `TASK_ALLOC_LOW21` | `0xac204` | `0xac27c` | +0x78 |
| `UMH_EXEC_WORK_STATIC` | `0xd39cc` | `0xd3a88` | +0xBC |

Structs (BTF-verified, matching `offsets.h`):

| Struct / field | Value |
|---|---|
| `sizeof(struct task_struct)` | `0x12c0` |
| `task_struct::cred` | `0x838` |
| `task_struct::loginuid` / `sessionid` | `0x8f8` / `0x8fc` |
| `sizeof(struct cred)` | `0xb0` (cred_jar alloc `0xc0`) |
| `sizeof(struct k_itimer)` | `0x108` |
| `workqueue_struct::dfl_pwq` | `0xb0` |
| `pool_workqueue::pool/wq/work_color` | `0x0 / 0x08 / 0x10` |
| `pool_workqueue::nr_in_flight/nr_active/max_active` | `0x1c / 0x5c / 0x60` |
| `worker_pool::worklist/nr_idle` | `0x28 / 0x3c` |
| `work_struct::data/entry/func` | `0x0 / 0x08 / 0x18` |
| `pipe_inode_info::bufs` | `0xa8` |
| `pipe_buffer::page/len/ops` | `0x0 / 0xc / 0x10` |
| `subprocess_info` | work `0x0`, complete `0x30`, path `0x38`, argv `0x40`, envp `0x48` |

## Vulnerability fix status

Disassembling the `begin_new_exec` (`0xffffffc0083ad6f4`) call sequence:

```
exchange_tids → transfer_pid ×3 → release_task
  → unshare_files → set_mm_exe_file → exec_mmap
  → posix_cpu_timers_exit → exit_itimers → flush_itimer_signals
```

The POSIX timer cleanup still happens after `exec_mmap`, which means the upstream fix
`acb03d3881818581052924a9bbbe92b8741ed448` (which moves the cleanup earlier, after `de_thread()`)
**was not backported**, and DZK2 can still trigger CVE-2026-98260.

## Reproduction method

```bash
# 1. 从 AP 取 boot.img
tar -xf AP_S9210ZCS6DZK2_*.tar.md5 boot.img.lz4
lz4 -d boot.img.lz4 boot.img
# boot header v4：内核位于 4096 偏移，长度取 header+8 处的 u32

# 2. 恢复符号
vmlinux-to-elf kernel vmlinux-dzk2.elf

# 3. 定标
VMLINUX=vmlinux-dzk2.elf KERNEL=kernel python3 tools/dzj3_profile_probe.py
```

BTF sits at `0x180b384` in the image, so the structs can be parsed directly without kernel sources.

## vermagic of the embedded ko (checked, no change needed)

The `kernelsu.ko` inside `ksud-s25u-kdp` is compressed with **deflate (raw, no zlib header)** and stored in
`.rodata` via rust-embed, so a string search will not find the plaintext. To decompress:

```python
d = open('ksud-s25u-kdp','rb').read()
o = zlib.decompressobj(-15)      # 从偏移 0x2d9a0 起
ko = o.decompress(d[0x2d9a0:])   # 369152 B
```

The extracted ko (369,152 B, KMI `android14-6.1`) has vermagic:

```
6.1.145-android14-11-3254743-abS9260ZCS6DZF2 SMP preempt mod_unload modversions aarch64
```

In other words it is not a DZJ3 string at all but the S24+ (S9260) DZF2 string — the fact that the same ko works on
S9210 DZJ3 already proves that **the kernel does not compare the version-number prefix inside vermagic**:
when `info->index.versions != 0` (the module carries a `__versions` section), the kernel's `same_magic()`
skips everything before the first space and compares only ` SMP preempt mod_unload modversions aarch64`.

The tail of DZK2's kernel vermagic is exactly the same, so **the ko needs no rebuild and ksud needs no repackaging**.

The other load conditions were checked on DZK2 as well:

- all 206 undefined symbols of the ko are found among DZK2's 103,523 symbols (0 missing);
- the runtime lookups KDP performs — `kdp_assign_pgd`, `kdp_usecount_dec_and_test`,
  `kallsyms_lookup_name` — all exist;
- the `__versions` section is empty (no CRC verification), so the module will not be rejected for symbol-version mismatch.
