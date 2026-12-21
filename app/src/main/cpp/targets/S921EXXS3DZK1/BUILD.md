# SM-S921E DZK1 (e1q) 98260 target build

标准流程：

- 固件：`S921EXXS3DZK1`（INS/OXM，One UI 9.0 / Android 17，安全补丁 2026-11-05）
- 内核：`6.1.162-android14-11-34343818-abS921EXXS3DZK1`，构建于 **2026-11-18 07:28:06 UTC**
- 来源：AP 包 `boot.img.lz4` → `boot.img`（header v4）→ raw Image 38,140,416 B
  内核 Image sha256 `51eb41928a15d473fe7bc540677760acfd92dcd98b854426ed9a0c277538928d`
- `vmlinux-to-elf`：103,783 symbols，base `0xffffffc008000000`
- **符号恢复校验**：`anon_pipe_buf_ops` 静态 `0xffffffc00922ad50`，真机 run.log 里
  `ops=0xffffffc0093fad6c` → slide `0x1d001c`，与该 run.log 的 `slide=0x1d001c` 完全一致。
- BTF：从 Image 里直接解析（118,232 types）。`pipe_inode_info.bufs 0xa8`、
  `pipe_buffer` 0x28、`task_struct.cred 0x838`、`cred.uid 0x4` / `securebits 0x24`、
  `k_itimer.it_signal 0x60`、`signal_struct.posix_cputimers 0x120` —— 与 EZIF 完全相同。

## 与 EZIF 的差异

`.data` 符号与所有结构体布局全部一致；只有四处 `.text` 地址移动，且均为 **+0x1c**：

| 常量 | EZIF（旧） | DZK1 | 变化 |
|---|---|---|---|
| `STATIC_TIMER_SITE` | `…08193940` | `…0819395c` | +0x1c |
| `CRED_SITE_STATIC`  | `…080e5308` | `…080e5324` | +0x1c |
| `UMH_EXEC_WORK_STATIC` | `…080d3be0` | `…080d3bfc` | +0x1c |
| `TASK_SITE_STATIC`  | `…080ac27c` | `…080ac27c` | 不变 |

与 EZK1 记录（"三处调用点 +0x1c"）同一模式，但 **DZK1 是 11-18 重编，EZK1 是 11-09**，
两者不是同一份内核，不能互用载荷。

## 旧载荷为什么会重启

旧 6.1.162 载荷的 `CRED_SITE_STATIC` 写成了 `prepare_creds+0x4`（函数序言），
而不是 `kmem_cache_alloc` 的返回地址。timer site 是**动态**发现的，所以错常量不会当场失败：
`g_slide = site0 - STATIC_TIMER_SITE` 静默产出一个假 slide（`0x1c0018`，真实为 `0x1d001c`），
之后所有派生地址全错。run.log 证据：`[credscan] site_low=0xb5324` —— 正是**错常量**+slide 的值
（正确应为 `0xb5340`）。假 slide 随后把 fake `pipe_buffer` 的 `->ops` 写成垃圾，
下一次 pipe 操作在 `pipe_inode_info+0xa8` 处 panic。

已加防护：`run_plant()` 在算出 slide 后校验其 64KB 对齐，不满足就报
`bad site … wrong offsets for this build` 并退出，不再带假 slide 进内核写。

## 编译

```bash
aarch64-linux-android34-clang -O2 -static -pthread -s -Wl,--build-id=none \
  -DRMS_PHYS_SCAN=0 -o libtimer timer_samtimer.c
```

- `libtimer`：463,448 B，sha256 `3faf1ef8f9daaa91501a8da4ce0994e8640d4f5daf0253086a7279f25d473252`
- 状态：exploit 链已真机跑到 UMH 注入并执行 ksud；KSU late-load 未成功（见下）

## 真机结论（SM-S921E / DZK1）

**成功。** 完整链路已实测通过，最终 `kernelsu 233472 0 - Live 0x0000000000000000 (O)`
出现在 `/proc/modules`，`su -c id` 返回 `uid=0 root context=u:r:ksu:s0`。

通过项：UAF `reaped=1`、cred 写入、fake `anon_pipe_buf_ops`、pipe 读写 primitive、
`pipe->bufs` bootstrap、`wq/pwq/pool` 链、UMH 注入（`uhexec` 以 `u:r:kernel:s0` uid=0 执行）。

关键结论：**驱动必须用 3.3.1 KDP。**

- 3.2.5：`ksud late-load` 返回 0，但内嵌 ko 的 vermagic 与
  `6.1.162-android14-11-34343818-abS921EXXS3DZK1` 不匹配，模块不加载。
- 3.3.1：会用用户态 `init_module`，vermagic 不匹配时从内核日志取目标值改写后重试，
  实测加载成功。

## 读日志时的两个假失败（重要）

1. `umh_action-stock.sh` 末尾的 `after: module=$(grep -c kernelsu /proc/modules)`
   会把 `module=` 打印成 0 —— 这是**时序**问题：grep 跑在 `late-load` 返回的同一瞬间，
   模块还没注册。几分钟后再看 `/proc/modules` 就有 `kernelsu`。
   不要据此判断失败。

2. `UMHPIPE_MISSING` 也不一定是失败：sentinel 文件缺失同样可以出现在注入已经生效的情况下。
   以 `dmesg` 里的 `KernelSU: ...` 和 `/proc/modules` 为准。

## 不要开 RMS_PHYS_SCAN

- `KERNEL_PHYS_LOAD = 0xa8000000` 已在真机验证（`[+] umh wq=0xffffff8001cfb800` 读回有效指针）。
- 扫描循环在 DZK1 上会卡死在 `pipe_read`（候选页不可读时没有超时），实测在 `pipe->bufs`
  之后挂死十分钟无输出。app 默认不编译该扫描，保持 `-DRMS_PHYS_SCAN=0`。
- 本机是 Snapdragon（SM8650），但 `0xa8000000` 依然正确 —— 与
  `docs/port-e1q-S9210ZCS6DZI1.md` 的 e1q 实测一致。

## marker 页校验的脆弱点

`pipe user pfn` 的候选数量每次开机不同（成功的几次是 `recs=4/5`，失败的一次 `recs=6`）。
候选页越多，marker 校验越容易在前几个候选上读到 0 而失败（`marker pfn verify failed`）。
这是 payload 的鲁棒性问题，不是 DZK1 定标问题；重开机会换一组候选。

## 其他

- 结构体布局取自 BTF，可信；`.text` 地址取自 kallsyms，已用 slide 交叉验证
  （`anon_pipe_buf_ops` 静态值 + slide 与真机 `ops=` 完全一致）。
- 软重启（`ksud soft-reboot`）在没装任何 KSU 模块时会返回非 0，属正常，不必重试。
