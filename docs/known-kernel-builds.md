# Kernel build number ≠ kernel identity (the EZK1 incident)

## Conclusion

The `-<build>-` number in `uname -r` **cannot uniquely identify a kernel**. Samsung rebuilds kernels without changing that number:

| firmware | `uname -r` | build time (/proc/version) | 98260 usable? |
|---|---|---|---|
| S928BXXU6EZIF | `6.1.162-android14-11-34343818-abS928BXXU6EZIF` | **Sep 19 08:12 UTC 2026** | ✅ tested |
| S9280ZHS6EZJ1 | `6.1.162-android14-11-34343818-abS9280ZHS6EZJ1` | **Oct 21 07:29 UTC 2026** | ✅ tested |
| S928BXXS6EZK1 | `6.1.162-android14-11-34343818-abS928BXXS6EZK1` | **Nov  9 00:05 UTC 2026** | ❌ 4-second reboot in testing |

The version strings of all three differ only in the model suffix and the build number is completely identical, but EZK1 is a kernel rebuilt in November;
judging by its behavior it most likely backported the posix-cpu-timers fix, and the 98260 payload hard-reboots the device when applied.

## How the App handles it

Two gates were added in `RootViewModel` (`coversBuild`):

1. **Build code blacklist** `KNOWN_BAD_BUILD_CODES = {"EZK1"}` — taken from `getprop`, applies under any circumstances
2. **Kernel build date blacklist** `KNOWN_BAD_KERNEL_BUILD_DATES = {"2026-11-09"}` —
   the date is parsed on the shell side from `cat /proc/version` (the app domain cannot read that file, so it goes through `shellExecutor`),
   and refreshed on the model page by `refreshKernelBuildDate()`

If either one hits → the 98260 entry is not selectable for that device, and a red warning appears at the top of the model page:
"Current kernel build (…) is known to be unable to use 98260: EZK1 reboots in 4 seconds, do not retry".

The model page also shows a date such as `Kernel build 2026-10-21`, so users can compare directly when reporting back.

## Adding new firmware later

- When the same build number shows up with a **new build date**, treat it as an "unknown kernel" first: do not blindly reuse the old payload
- After obtaining that firmware's `boot.img`, run a vmlinux diff (`do_timer_create`, `posix_cpu_timer_del` …)
  to confirm whether 98260 is still present, then decide between recalibrating or marking it unsupported
- If confirmed unusable, add the build code to `KNOWN_BAD_BUILD_CODES` and the date to `KNOWN_BAD_KERNEL_BUILD_DATES`

## Correction (2026-12-01): EZK1 did **not** fix 98260

Previously (11-30) we judged that 98260 had already been fixed, based on "EZK1 reboots in 4 seconds when given the EZIF payload"; that conclusion is **wrong**.
p1pkin pointed out in #53 that XDA already has a case of 98260/SamTimer succeeding on EZK1; after re-analysis we confirmed:

- EZK1 is a **rebuilt kernel** (`#1 SMP PREEMPT Mon Nov 9 00:05:06 UTC 2026`, EZIF is `Sep 19`)
- The old EZIF payload's static addresses don't match EZK1 → wrong addresses get written → 4-second reboot; **the vulnerability was not fixed**
- Therefore EZK1 only needs **per-build calibration** (same as the S24 FE), and 98260 can be supported again once calibrated

Current handling:

- The App still temporarily blocks 98260 by build code `EZK1` (to prevent users from triggering reboots with the old EZIF payload),
  and the message text was changed to "a dedicated payload is being calibrated"
- Once `S928BXXS6EZK1`'s `boot.img` is available: recalibrate kallsyms + BTF + the three `kmem_cache_alloc`
  call sites → `targets/S928BXXS6EZK1/libtimer` → lift the block
- The earlier advice to "downgrade to EZJ1" is void: no downgrade is needed

> Lesson: the same build number + a different build date only proves "the kernel was rebuilt"; you cannot directly infer "the vulnerability was fixed".
> You must inspect the vmlinux or verify on a real device, then cross-check against XDA/community evidence.

## Correction (2026-12-05): DZK2 did **not** fix 98260 / 43499

We previously recorded that "after the China DZJ3 build both chains are fixed"; that conclusion **is withdrawn**. After actually downloading `S9280ZCS6DZK2`'s
boot.img and recovering the vmlinux, we compared it function by function against DZH3 on the same branch (6.1.145 + 3254743, 2026-08-12):

| path | DZH3 → DZK2 |
|---|---|
| `do_timer_create` / `prepare_creds` / `dup_task_struct` | byte-for-byte identical |
| `exit_itimers` / `posix_cpu_timers_exit(_group)` | byte-for-byte identical |
| timer cleanup call order in `begin_new_exec` | identical (only two extra dma-buf calls) |
| `rt_mutex_adjust_prio_chain` / `futex_*` / `exit_robust_list` (43499) | byte-for-byte identical |

DZK2 is merely a rebuild whose addresses shifted (timer `0x8193520`, cred `0x80e5158`, task `0x80ac27c`),
and the security patch level is still 2026-10-05. Conclusion:

- At the code level no fix for 98260 / 43499 is visible; DZK2 most likely still works, but **needs real-device verification**
- The "block everything after China DZJ3" logic in v3.8.0-alpha.4 has been withdrawn (the Release has been deleted as well)
- Only if real-device testing fails does it mean mitigation at the config/runtime-policy level; tighten again according to measured data at that point
