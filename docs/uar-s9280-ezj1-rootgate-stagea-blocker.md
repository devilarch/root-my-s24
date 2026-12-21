# CVE-2026-143204 (UAR) — SM-S9280 EZJ1: root gate reached, Stage A blocked by Android 17's `shell_block_io_uring`

Date: 2026-12-17  
Device: SM-S9280 (e3q) `S9280ZHS6EZJ1`  
Kernel: `6.1.162-android14-11-34343818-abS9280ZHS6EZJ1`  
Environment: Android 17 / One UI 9, arm64, 39-bit VA, 4KB pages, `CONFIG_CFI_CLANG=y` (Enforcing), `CONFIG_LTO_NONE=y`, `CONFIG_RANDOMIZE_BASE=y`, `CONFIG_ARM64_PTR_AUTH=y`

## 1. Conclusions

1. **The original 288 failed attempts were not because the kernel lacks this vulnerability, nor because 6.1's TCP semantics differ.** The 6.1.162 UAR path is identical to 5.10, and the `unhashed_state` fix is absent.
2. **The real cause of failure was timing**: `net.core.optmem_max=20480` caps the classic-BPF delay at about 20–27µs, while establishing the new V/Q connection after `morph` and enqueuing the V packet into the victim's OOO queue takes at least about 91µs (median about 119µs). The child is cloned before V is enqueued, so `victim_rmem` stays at 1344 (the truesize of a single 64-byte OOO skb), and the root gate never passes.
3. **Changes that make the root gate pass**: bind the old thread to the slow core CPU0 (lengthening the filter/delay), bind morph to CPU2, and bind V/Q to the idlest fast cores CPU6/7; enable `PHONE_WARM` at compile time (busy-wait 50ms on the V/Q CPUs before each attempt to raise the frequency); and, after `old_joined` and before reading `TCP_INFO`/`SO_MEMINFO`, wait 1ms so the deferred loopback softirq/child purge can complete.
4. **Root gate reached**:
   ```
   RACEPOST a=1 pooo=1 rmem=0 bl=0 pie=0 rme=0 root=1 mb=0 mp=0 mbr=0 mbe=0
   STEP_ROOT attempt=14 delay=104 stage=1
   ```
5. **Stage A is blocked because Android 17 SELinux blocks io_uring wholesale**: not only SQPOLL, but plain `io_uring_setup(0)` also returns `EACCES` (measured after the reboot). The policy contains `(typetransition shell shell anon_inode "[io_uring]" shell_block_io_uring)`, and shell has no allow at all for `shell_block_io_uring`; only fastbootd/logd/snapuserd/statsd have `io_uring` allow. `security_uring_sqpoll()` → `selinux_uring_sqpoll()` inside `io_sq_offload_create()` is the second gate for SQPOLL. The current Stage A depends on io_uring's `sq_creds`/`sq_data`, the SQEs mapping and 16 `IORING_SETUP_ATTACH_WQ` rings, so it cannot continue in the shell domain; nor does a "non-SQPOLL rework" that switches the primary to a plain ring work, because the plain ring is rejected the same way.
6. **The device was rebooted on 2026-12-17 with the user's explicit consent**, QUARANTINE was cleared, and boot is normal; the temporary KSU root was lost as expected. Measured after the reboot: `Seccomp: 0`, `getenforce` Enforcing, and both plain/SQPOLL `io_uring_setup` from shell return `EACCES`; `CONFIG_SYSVIPC` is not enabled and `/dev/mqueue` does not exist.

## 2. Root cause of the original failure (`pooo=0` / `rme=0` / `rmem=1344`)

### 2.1 The 6.1.162 UAR code path is the same as 5.10

- `tcp_v6_rcv()`'s `TCP_NEW_SYN_RECV` branch: `sk = req->rsk_listener`; it checks `sk->sk_state != TCP_LISTEN` **before** `tcp_filter(sk, skb)`, and after the filter it calls `tcp_check_req()` directly without re-checking the listener state.
- `tcp_check_req()` calls `inet_csk(sk)->icsk_af_ops->syn_recv_sock()` → `tcp_v6_syn_recv_sock()` → `tcp_create_openreq_child()` → `inet_csk_clone_lock()` → `«redacted:sk_…()`/`sock_copy()`, copying the parent's `out_of_order_queue`/`ooo_last_skb`.
- `tcp_create_openreq_child()` does not clear the OOO queue.
- `inet_csk_complete_hashdance()` → `inet_csk_reqsk_queue_add()` finds `sk->sk_state != TCP_LISTEN` → `inet_child_forget()` → `tcp_disconnect(child)` → `skb_rbtree_purge(&tp->out_of_order_queue)` frees the OOO skb; the parent still holds a pointer to the same node.
- The target kernel does not contain the `unhashed_state` fix from commit `8cc3aef0cb19`; 6.1.162's `tcp_v6_rcv`/`tcp_check_req`/`tcp_create_openreq_child` are semantically identical to the corresponding 5.10.252 functions.

### 2.2 `rme` is not 1; the real failure is `victim_rmem=1344`

Among the 288 saved logs, `rme=1` **never occurs**:

```
run.log:  grep -c "rme=1" = 0
run2.log: grep -c "rme=1" = 0
```

`rmem=4294967295` only appears when `usable_gate` is false — in that case `read_socket_meminfo()` is never called and `victim_rmem` keeps its initialized value `UINT_MAX`. Among the `pi=1` attempts that actually perform the gate read:

```
RACEPOST a=1 pooo=1 rmem=1344 bl=0 pie=0 rme=0 root=0
```

That is, `SO_MEMINFO` **succeeds** (`rme=0`) and returns `rmem=1344`. `1344` is exactly the truesize of one 64-byte V OOO skb; because that V skb had not been enqueued when the child was cloned, the child purge cannot remove it from the parent's accounting.

### 2.3 Filter window vs connection latency

- `net.core.optmem_max = 20480`; 600 `SKF_AD_PAY_OFFSET` classic filters attach successfully (about 2400 eBPF instructions after conversion), while 620 gives `ENOMEM`.
- Measuring child creation time in pairs (0 vs 600 `PAY_OFFSET`): the mean difference is about **19–27µs**; with a 1-byte old payload the mean difference is about 7µs, and with 100 bytes about 24µs (affected by system load). That is, the filter window F ≈ **20–27µs**.
- Across the 237 successful connection attempts in `run2.log`, the minimum `v_send - morph` is **91.094µs**, the median **119.375µs**; the minimum `q_conn_ret - morph` is about 29µs. That is, at least L ≈ **91µs** elapses from morph to V being enqueued.
- So even if morph lands exactly inside the filter, F is far smaller than L; the child is inevitably cloned before V is enqueued, giving `pooo=1, rmem=1344`. This is the direct cause of 288 attempts without root.

### 2.4 Amplifiers tried but ineffective/unusable

- **NLATTR**: `SKF_AD_NLATTR` returns 0 outright when `skb_is_nonlinear()`; TCP data skbs are necessarily nonlinear (the payload lives in page frags), so no amplification is possible.
- **eBPF bounded loops**: `bpf(BPF_PROG_LOAD)` returns `EACCES` for shell (SELinux), so they cannot be loaded.
- **MOD/DIV chains**: the arm64 JIT emits `UDIV+MSUB` for `MOD K` and `UDIV` for `DIV K`; but each is one eBPF instruction with a maximum of about 2500, and measured results are on the same order as 600 PAY_OFFSET filters (about 15–27µs), with no order-of-magnitude gain.
- **IND frag-walk**: `BPF_LD|BPF_IND` goes through `skb_copy_bits()` to walk the frags, but each is 8 eBPF instructions, 300 attach successfully, and the measured extra latency is drowned by scheduling noise with no stable benefit.
- **IPI storm**: compiled with `-DPHONE_CHILD_OLD -DPHONE_MEMBARRIER -DPHONE_MPROTECT -DPHONE_OLD_HOLD`, the child helper interrupts the old CPU with `mprotect`/`membarrier` (run5 `mp=33`). 32 attempts still gave `root=0`, and it left 6 `distinct-old` orphan processes (SIGKILLed after verifying PID/comm/PPID). Cleanup logic has been added, but this direction has not been shown to work.
- **1-byte old payload**: `send()` returns in about 0.7µs and the child is created in the following softirq (about 60µs later); the old implementation's `pi=1` (`old.done==0`) is only a false positive from a 65KB copy/send that had not returned yet, and does not mean the old packet is still in the filter.

## 3. Changes that make the root gate pass

### 3.1 CPU binding

`exploit/pwn_stage.c:1634-1637`:

```c
static const int old_pref[]   = { 0, 1, 2, 3, 4, 5, 6, 7 };
static const int morph_pref[] = { 2, 3, 1, 0, 4, 5, 6, 7 };
static const int v_pref[]     = { 6, 7, 4, 5, 3, 2, 1, 0 };
static const int q_pref[]     = { 7, 6, 5, 4, 3, 2, 1, 0 };
```

The original values were `old=2, morph=3, v=6, q=4`. The new binding is `old=0` (an A520 little core at 2.26GHz, lengthening the filter and old send), `morph=2`, and `v=6`, `q=7` (the idlest high-frequency cores on the device, shortening handshake/packet-send latency).

### 3.2 `PHONE_WARM` pre-warming

`uar_ubuntu_race.c` already has warming code under `#ifdef PHONE_WARM` (before each attempt it binds the main thread to v_cpu/q_cpu in turn and busy-waits for 50ms to raise the frequency). It must be compiled with `-DPHONE_WARM`; the default `build.sh` does not include that macro.

### 3.3 1ms grace after old join

`exploit/uar_ubuntu_race.c:1929`:

```c
/* send() may return before the loopback softirq finishes tcp_v6_rcv(). */
busy_wait_us(1000U);
post_info_error = read_ooo_packets(victim_fd, &victim_ooo_after);
rmem_error = read_socket_meminfo(victim_fd, &victim_rmem, &victim_backlog);
```

`send()` returning does not mean the old packet's `tcp_v6_rcv()`/`tcp_check_req()` has finished on the old CPU; the 1ms grace lets the deferred softirq and child purge complete, which is required to observe `rmem=0`.

### 3.4 Build command

```sh
export ANDROID_NDK_HOME=/home/nt/项目/samsung_root_research/06_工具链/android-ndk-r29
CC=$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android29-clang
cd /home/nt/固件/uar_work/s24u_ezj1/exploit
$CC -static -O2 -pthread -I . -DPHONE_WARM -o pwn_stage_warm pwn_stage.c
```

(`kernel_params.h` has already been filled in for EZJ1; the work2 check at `pwn_stage.c:1362` has been changed to `KP_IO_FALLBACK_REQ_FUNC_JT + stage_a_slide`.)

### 3.5 Success log (`logs/run6.log`)

```
line 102: STEP attempt=14 delay=104 cpus old=0 morph=2 v=6 q=7
line 103: RACEGATE a=1 ooo=1 vd=1 ps=1 pi=1 conn=1 lbv=1 qe=0 ve=0
line 104: RACETIME a=1 old_start=441107388695371 old_end=441107389120319 old_ns=424948 morph=441107388811412 v_send=441107388908704 v_from_start=94927
line 107: RACEPOST a=1 pooo=1 rmem=0 bl=0 pie=0 rme=0 root=1 mb=0 mp=0 mbr=0 mbe=0
line 108: STEP_ROOT attempt=14 delay=104 stage=1
line 109: STEPINFO q_fd=50 victim_fd=43 aux_rx=49 q_cpu=7 pin=0 cpu=7 ti_rc=0 state=1 unacked=2 sacked=1 lost=1 retrans=1 notsent=0 snd_wnd=67584 cwnd=1 q_queued=0 rcv_ooo=0
line 110: QUARANTINE success=0 reason=cred io_uring primary setup failed; hazardous descriptors retained
```

Timing of the successful attempt: morph happened at `old_start + 116.041µs`; `v_send` at `morph + 97.292µs` (`q_lane.start + 94.927µs`); `old_end` at `old_start + 424.948µs`, i.e. the old 65KB `send()` was still in progress when V was sent. The subsequent softirq/child purge completed within the 1ms grace, and `rmem` went from 1344 to 0.

## 4. Stage A failure: Android 17 SELinux blocks shell's entire io_uring

### 4.1 Failure location

`exploit/pwn_stage.c:1096`:

```c
primary = cred_uring_setup(IORING_SETUP_SQPOLL, 0);
if (primary < 0)
    distinct_quarantine("cred io_uring primary setup failed", false);
```

`cred_uring_setup()` calls `syscall(__NR_io_uring_setup, 1, &params)`. The first failure was `flags = IORING_SETUP_SQPOLL`; but the post-reboot probe proved that **the plain ring fails too**.

### 4.2 Post-reboot probe: both plain and SQPOLL give EACCES

A small probe that only calls `io_uring_setup()` and immediately closes it (`lab/uringprobe.c`) was run in a shell after the reboot:

```
plain: fd=-1 errno=13 (Permission denied)
sqpoll: fd=-1 errno=13 (Permission denied)
```

Confirmed at the same time: `uid=2000(shell)`, `getenforce=Enforcing`, and `/proc/self/status` shows `Seccomp: 0`, `Seccomp_filters: 0`. So this is not seccomp but a kernel/SELinux permission denial. `pwn_stage`'s quarantine message does not print errno.

### 4.3 SELinux root cause: the `shell_block_io_uring` anon_inode

Device policy `/system/etc/selinux/plat_sepolicy.cil`:

```
(type shell_block_io_uring)
(roletype object_r shell_block_io_uring)
(typetransition shell shell anon_inode "[io_uring]" shell_block_io_uring)
```

That is, when the shell domain creates an anon_inode named `[io_uring]`, SELinux forcibly labels it `shell_block_io_uring`. Shell has no allow at all for that type; the only `io_uring`-related allows in the whole policy are:

```
(allow fastbootd self (io_uring (sqpoll allowed)))
(allow logd self (io_uring (sqpoll allowed)))
(allow snapuserd self (io_uring (sqpoll allowed)))
(allow snapuserd ublk_control_device (io_uring (cmd)))
(allow statsd self (io_uring (sqpoll allowed)))
```

Therefore `anon_inode_getfile_secure("[io_uring]", ...)` inside `io_uring_create()` is denied when creating the fd and returns `EACCES`; this step happens before the SQPOLL logic, so **both the plain ring and the SQPOLL ring fail**.

SQPOLL has a second gate as well: on the target, `io_sq_offload_create+0x8c` (`0xffffffc009117e64`) calls `security_uring_sqpoll` → `selinux_uring_sqpoll` (`0xffffffc0086f49c0`) → `avc_has_perm(state, sid, sid, class 0x60, perm 0x2, NULL)`; class `0x60` is `io_uring` and perm `0x2` is `sqpoll`. Even if the anon_inode were allowed, shell has no `io_uring sqpoll` allow.

### 4.4 Why the current Stage A depends on io_uring (and why a plain substitute does not work either)

- `io_ring_ctx`'s `sq_creds` (offset 408) and `sq_data` (offset 416) are only assigned in `io_sq_offload_create()` (6.1.162 `io_uring/sqpoll.c:380-381`). For a plain ring, `sq_creds`/`sq_data` are NULL.
- Stage A's `STAGEA` check requires `cred_value` (`sq_creds`) to be valid; `build_fake_sqes_page()` writes `stage_a_cred + KP_CRED_FAKE_ANCHOR_OFF` into the fake proto's `KP_PROTO_FAKE_FIELD_E8_OFF` (`pwn_stage.c:613`).
- Stage A also requires `cred_post_fds_made >= 16`; these fds come from `io_uring_setup(IORING_SETUP_SQPOLL | IORING_SETUP_ATTACH_WQ, primary)` (`pwn_stage.c:1286`); `stage_a_prepare_control_page()` does `mmap(IORING_OFF_SQES)` for each ring and writes the fake control page.
- Even if the primary were changed to a plain ring, plain `io_uring_setup()` is likewise rejected by `shell_block_io_uring`, so the "non-SQPOLL plain ring rework" route is disproven as well. Stage A must either replace the entire io_uring dependency or resolve io_uring permissions for the shell domain.

### 4.5 Concrete differences between 5.10 / Android 17

- 5.10.252 `security/security.c` has no `security_uring_sqpoll` / `security_uring_override_creds` / `security_uring_cmd`; 6.1.162 `security/security.c:2708-2719` adds these three hooks.
- NothingOS policy on 5.10 lacks Android 17's `*_block_io_uring` / `(typetransition shell shell anon_inode "[io_uring]" shell_block_io_uring)` blocking.
- So the Nothing Phone 2 5.10 reference implementation can create io_uring, while SM-S9280's Android 17 policy blocks shell's io_uring wholesale. 6.1.162's UAR TCP logic itself is the same as 5.10 (see 2.1); Stage A's blockage comes from Android 17's io_uring LSM/SELinux policy, not from a UAR fix.

## 5. Current device state

- `adb reboot` was executed after the user's explicit consent (2026-12-17); the device reconnected to wireless adb after about 72s, `uptime` was about 1 min, and boot was normal.
- QUARANTINE state was cleared: no `pwn_stage`/`distinct-old` processes, and the hazardous fds were closed by the reboot.
- The temporary KSU root was lost as expected; the current shell is `uid=2000(shell)`, `Seccomp: 0`, SELinux Enforcing.
- Post-reboot probes confirm plain/SQPOLL `io_uring_setup` both return `EACCES`.
- Until the io_uring blockage is resolved or the post-UAF approach is changed, do not run the old Stage A/full exploit again (it will trigger QUARANTINE again).

## 6. Next steps

1. **Reproduce the root gate**: rerun `pwn_stage_warm` under low load (`REBIRTH_PASSES=1`) to confirm `root=1` is reproducible; this step does not need Stage A.
2. **Stop using io_uring after the UAF** (because shell's entire io_uring is blocked by SELinux):
   - SysV `msg_msg` is unusable: `CONFIG_SYSVIPC` is not enabled and `/proc/sys/kernel/msgmax` etc. do not exist.
   - POSIX mqueue is unusable as well: `CONFIG_POSIX_MQUEUE=y` but `/dev/mqueue` does not exist and is not mounted; the bionic NDK has no `mqueue.h`; `mq_open` cannot be used, and mounting requires `CAP_SYS_ADMIN`.
   - So neither the Ubuntu PoC's msg_msg route nor the 5.10 Android io_uring route is available in the current shell. A new "kernel address leakable + user-writable content" object must be found to place the fake sk_buff/sock/proto:
     * `sk_buff` linear data buffer: try leaking `skb->head` via the UAF and writing fake objects through socket send;
     * `pipe_buffer`/pipe page: leak `pipe_buffer->page`, compute the page address using the vmemmap/direct-map base, with content controlled by writes;
     * other controllable kmalloc-2k objects (controllable size/slab/content, leakable address).
   - This means redesigning Stage A's leak and fake page construction, which is the main follow-up workload.
3. **Diagnostic route**: if the temporary KSU root is regained (it was lost after the reboot), SELinux can temporarily be set permissive or an io_uring allow can be added for shell, in order to validate the current Stage A/B parameters; but this is not the final path for uid 2000.
4. **Domain route**: only fastbootd/logd/snapuserd/statsd have `io_uring` allow; without root/another vulnerability shell cannot perform a domain transition, so investing in this route is not recommended.

## 7. Artifacts

- Success log: `/home/nt/固件/uar_work/s24u_ezj1/logs/run6.log`
- Failure baseline logs: `/home/nt/固件/uar_work/s24u_ezj1/logs/run2.log`, `run.log`
- CPU binding patch: `/home/nt/固件/uar_work/s24u_ezj1/docs_patches/pwn_stage_cpu_prefs.patch`
- grace/diagnostics patch: `/home/nt/固件/uar_work/s24u_ezj1/docs_patches/uar_ubuntu_race_grace_diag.patch`
- Sources: `/home/nt/固件/uar_work/s24u_ezj1/exploit/{pwn_stage.c,uar_ubuntu_race.c,kernel_params.h}`
- Built binary: `/home/nt/固件/uar_work/s24u_ezj1/exploit/pwn_stage_warm`
- io_uring probe: `/home/nt/固件/uar_work/s24u_ezj1/lab/uringprobe.c` (both plain/SQPOLL return `EACCES` under shell)
- Note: SysV IPC is not enabled; `/dev/mqueue` does not exist, so the POSIX mqueue probe cannot run on the device (the NDK has no `mqueue.h` either).
