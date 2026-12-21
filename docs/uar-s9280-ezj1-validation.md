# CVE-2026-143204 (UAR) validation record — SM-S9280 EZJ1

Date: 2026-12-17, physical device SM-S9280 `S9280ZHS6EZJ1`, kernel `6.1.162-android14-11-34343818` (`CONFIG_CFI_CLANG=y`, `RANDOMIZE_BASE=y`, `LTO_NONE`).

## Conclusion

- The kernel does **not** contain the `CVE-2026-143204` fix: the `unhashed_state` field does not exist (the fix only reached stable in 6.1.195 / 6.6.165 / 6.12.122)
- After filling in `kernel_params.h` for the EZJ1 kernel using the `xplicit-dev/CVE-2026-143204-UAR-Android` template, `pwn_stage` runs normally from adb shell (uid 2000, seccomp 0)
- **The trigger stage did not succeed**: all 32 + 256 attempts yielded `RACEPOST root=0` (`pooo=0 rmem=0xffffffff bl=0xffffffff`), and STAGEA was never reached; no panic, no reboot
- Conclusion: the race timing tuned on 5.10 (Nothing Phone 2) does not hold directly on 6.1.162; the trigger parameters need to be re-tuned for 6.1 TCP behavior, so this cannot serve as a root solution for now

## Parameters (kernel shared by EZIF/EZJ1, source `vmlinux_s9280_ezif.elf` + BTF)

Symbols: `sock_rfree=0xffffffc008e31adc`, `__sock_wfree=0xffffffc008e3179c`, `io_rsrc_put_work=0xffffffc0087c6c98`, `io_fallback_req_func=0xffffffc009116d24`, `selinux_state=0xffffffc00a542618`, `anon_pipe_buf_ops=0xffffffc00922ad50`, `fair_sched_class=0xffffffc0097808c8`

Structures (BTF): task_struct stack 56 / sched_class 832 / group_leader 1648 / thread_group 1760 / thread_node 1776 / real_cred 2096 / cred 2104; io_ring_ctx rings 16 / sqes 120 / sq_creds 408 / sq_data 416 / rsrc_put_work.func 856 / fallback_work.func 1080; sk_buff destructor 96, end 212, head 216, truesize 232, users 236, fclone_ref 496; sock sk_prot 40, backlog.rmem_alloc 240, forward_alloc 264; proto memory_allocated 256; cred cap_effective 56; *** 340 (used for the selinux enforcing subtraction)

KASLR: 64KB alignment (0x10000, mask 0xffff, measured S24 slide 0x30000–0x1b0000), VA window `[0xffffff7f80000000, 0xffffffc000000000)`.

## Running

```
/data/local/tmp/uar/pwn_stage   (REBIRTH_PASSES=1 / 8, REBIRTH_EXIT_ON_FAIL)
```

Logs: `/data/local/tmp/uar/run.log` (32 attempts), `run2.log` (256 attempts). The device remains normal, no ROOTED_FLAG, SELinux Enforcing.
