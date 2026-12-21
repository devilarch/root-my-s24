# RootMyS24 v3.8.0-alpha.3

Prerelease (alpha). Focus: **EZK1 (the kernel rebuilt in 2026-11) is recalibrated from boot.img, restoring 98260 support**.

## EZK1 support (#53/#63)

EZK1 is no longer permanently intercepted as "98260 fixed". After recovering vmlinux from the
`S928U1UES6EZK1` boot.img provided by p1pkin and comparing it with EZIF:

| Item | EZIF (Sep 19) | EZK1 (Nov 9) |
|---|---|---|
| `k_itimer` size / `it_signal` | 0x108 / 0x60 | 0x108 / 0x60 (same) |
| `cred` size / `uid` | 0xb0 / 0x4 | 0xb0 / 0x4 (same) |
| `task_struct.cred` | 0x838 | 0x838 (same) |
| `SELINUX_STATE` / `PANIC_ON_WARN` | same | same |
| `do_timer_create` allocation site | 0x8193940 | **0x819395c (+0x1c)** |
| `prepare_creds` allocation site | 0x80e5308 | **0x80e5324 (+0x1c)** |
| `call_usermodehelper_exec_work` | 0x80d3be0 | **0x80d3bfc (+0x1c)** |

Conclusion: EZK1 only shifted three addresses by +0x1c because of the rebuild; the struct layout is unchanged. Generated:

- `targets/S928BXXS6EZK1/libtimer`
- `targets/S928WVLU6EZK1/libtimer`
- `targets/S928U1UES6EZK1/libtimer`
- `targets/S928USQU6EZK1/libtimer`
- entry `S928BEZK1` (**untested, goes to all/exp first**, moves to s24 after real-device feedback)

Safety net: EZK1 variants without a target (future new build strings) are stopped before the run starts
(the `hasPerTargetLibtimer` guard), so they will not fall back to the old e3q payload and reboot.

## Known issues

- The EZK1 payload comes from `timer_samtimer.c` + the constants above, with `RMS_PHYS_SCAN` enabled; not yet verified on a real device
- The S24 FE UFEZJ6 payload still needs rebuilding per the BTF diff (explained in alpha.2)
- M56 / DZK2 awaiting calibration
