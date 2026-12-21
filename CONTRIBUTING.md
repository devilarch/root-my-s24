# Contributing

Thanks for offering to help. What this project needs most is **model/firmware adaptation**, followed by
failure reports that come with a log.

---

## Reporting a problem

Please use the **issue templates** in the repository (Bug / success report / feature request). They already
list the information required, and these items are the prerequisites for diagnosis:

- the full model number (`SM-S9280` and so on)
- the OS version / One UI version
- the **complete kernel version string** — `adb shell uname -r`, the whole line, shaped like
  `6.1.145-android14-11-3254743-abS9280ZCS6DZH3`. **Do not send only the build number at the end**:
  the same build number can have different offsets on different platforms.
- the internal build number (Settings → About phone → Software information, or `getprop ro.build.display.id`)
- app version + engine (GhostLock 43499 / 98260 UAF) + KSU driver version (3.2.5 / 3.3.0)
- the **run log ID** (since v3.6.3: run-log page → "copy ID"), or simply paste the full log
- which step failed (the last `[*]` / `[-]` line in the log)

With these, most problems can be located at a glance, for example:

> The kernel build number `33419968` differs from the already-adapted `3254743` → the payload cannot be
> reused and needs its own calibration.

> For the 98260 engine, always state **which attempt within a single boot** this is: repeated attempts in
> the same boot dirty the kernel state and the log breaks off mid-plant.

---

## Model adaptation (the most valuable contribution)

The project has two engines with different payload structures and different adaptation flows:

| Engine | Applies to | Payload location | Calibration basis |
|---|---|---|---|
| **GhostLock 43499** | older firmware (6.1.145 and earlier) | `app/src/main/assets/cve-2026-43499-<build number>` | symbol table + p0 fingerprint |
| **98260 UAF** | newer firmware such as One UI 9.0 / 6.1.162 | `app/src/main/assets/samtimer/targets/<TAG>/libtimer` | symbol table + BTF + call-site disassembly |

### 43499 payload adaptation

Even within the same SoC family you **cannot** simply reuse someone else's payload — with a different
kernel build number, or even the same build number on a different platform, symbol offsets can differ
(e3q and e1q are both `…-android14-11-3254743-…`, yet 11 offsets differ in practice). So every item has to
be calibrated individually.

Rough flow (see the complete worked example in `docs/port-e1q-S9210ZCS6DZI1.md`):

1. Extract `boot.img` from the official firmware package → kernel segment (mind the boot header version and
   the kernel segment offset)
2. Recover symbols with `vmlinux-to-elf`
3. Calibrate each offset in `target.h` (`llvm-nm`, plus a pointer scan where necessary)
4. Confirm `P0_KERNEL_PHYS_LOAD` — this one often has to change per model
   (for example `0x80080000` gets stuck forever at `p0 physical write status=256 ok=0`, and only
   `0xa8000000` passes)
5. Generate the p0 fingerprint table
6. Build the payload
7. **Verify on a real device**

### 98260 payload adaptation (per-target, since issue #40)

The common 98260 payload is `samtimer/libtimer` (covering EZIF/EZJ1). **Only add build-number-specific
payloads; never modify the common payload:**

```
app/src/main/assets/samtimer/targets/<TAG>/libtimer   # required, exploit payload compiled per build number
app/src/main/assets/samtimer/targets/<TAG>/uhexec     # optional, only if different from the common version
app/src/main/assets/samtimer/targets/<TAG>/ksud       # optional, only if the common 3.2.5 driver cannot load
```

- `<TAG>` = the **full build number in upper case** (e.g. `S9280ZCS6DZJ3`; do not use a four-character
  abbreviation like `DZJ3`)
- runtime selection is already implemented: if `samtimer/targets/<device build number>/` exists it is used,
  otherwise it falls back to the common payload
- put the sources in `app/src/main/cpp/targets/<TAG>/` (offsets header + build notes) and attach to the PR:
  - the **SHA-256** and size of `libtimer`
  - the build command (NDK version + flags)
  - the calibration record (where the symbols came from, which structures BTF was checked against, the
    failure signature)

98260 calibration must cover at least:

1. the **address of the return instruction** of `kmem_cache_alloc(posix_timers_cache, …)` in
   `do_timer_create()` (`*_STATIC` / `*_LOW21`), used to match tracefs records
2. the cred/task allocation points in `prepare_creds()` / `dup_task_struct()`
3. static symbols: `selinux_state`, `panic_on_warn`, `system_unbound_wq`,
   `call_usermodehelper_exec_work`, `root_user`, `init_user_ns`, `anon_pipe_buf_ops`, etc.
4. structure offsets (BTF-checked): `k_itimer`, `signal_struct.posix_cputimers`, `workqueue_struct` /
   `pool_workqueue` / `pool`, `pipe_buf_ops`, `cred`, `task_struct`
5. kernel-line constants such as `KERNEL_PHYS_LOAD` and `WQ_DFL_PWQ_OFF` (they differ between 6.1.145 and
   6.1.162)

> Offsets can only be reused within the same kernel build number (the `<build>` in
> `6.1.145-android14-11-<build>-ab<BUILD>` must match); on a different platform (e3q / e1q) every item must
> be re-checked even when the build number is identical.

### Hard requirements when submitting a PR

| Requirement | Why |
|---|---|
| **Verified on a real device, with the verification conditions stated** | an unverified payload that gets merged will be flashed onto real devices by users |
| attach the payload's **sha256 and size** | makes it checkable and prevents the binary being swapped |
| attach the **complete offset comparison table** (against platforms already in this project) | so the next person adapting can see the pattern |
| for 98260 payloads, attach the **BTF / disassembly evidence** | a wrong structure offset does not mean "it won't run", it means an immediate panic |
| attach the **failure signature** (the pitfalls you hit) | so later readers can tell "payload mismatch" from "the race never ran" |
| new or modified payloads **must not** contain any behaviour that contacts the network, downloads, or executes third-party code | this is a privilege-escalation tool; the user's trust cost is extremely high |
| note the origin and license of third-party ksud / module assets (MIT / Apache-2.0 / GPL) | this repository is GPL-3.0, so redistribution must be permitted |

A PR usually has to touch these places:

```
# GhostLock 43499
app/src/main/assets/cve-2026-43499-<build number>   # payload
app/src/main/kotlin/.../RootViewModel.kt        # add one FirmwareVersion entry
server/payloads.json                            # add one entry to the online manifest
docs/port-<platform>-<build number>.md          # port report

# 98260 UAF
app/src/main/assets/samtimer/targets/<TAG>/libtimer
app/src/main/cpp/targets/<TAG>/                 # offsets header + build notes
docs/port-98260-<TAG>.md                        # calibration record
```

Please mark new entries as `tested = false` by default, and only change it to `true` once it has passed on
a real device.

---

## Building and releasing it yourself (fork)

**Forking is fine, but please read the "if you fork and build it yourself" section in `AGENTS.md` first.**
Summary:

1. **Change the statistics upload endpoint** (`LogUploader.DEFAULT_ENDPOINT`, `PayloadStatus.ENDPOINT`), or
   set it to `""` to turn uploading off entirely.
2. **Use your own signing keystore.** The server distinguishes official from third-party builds by
   signature; a non-official signature is recorded as `third_party` and **excluded from the statistics** —
   so forgetting to change the endpoint will not pollute the official success rate, but it will still
   consume official bandwidth.
3. **Self-built payloads do not require changing the server manifest**: non-official builds automatically
   skip the online manifest and use only the bundled payloads.
4. **Do not copy someone else's payload**, for the reasons above.

---

## Code conventions

- branch off `main`, and target your PR at `main`.
- commit messages should explain **why** the change was made, not just what changed; where there was a
  trade-off, write the trade-off down.
- comments should explain "why"; the code itself says "what".
- when adding user-visible strings, also add `values-zh-rCN` / `values-zh-rTW` / `values-zh-rHK`
  (English lives in `values/`). A missing translation falls back to English without erroring.
- after changing app behaviour, verify the affected path on a real device at least once.
- when adding an AIDL method, update `IRootService.aidl` and the implementation in `SamTimerUserService`
  together, and keep it backward compatible (an old UserService process may still be running).

## What will not be merged

- new payloads **without on-device verification** (better to take none at all)
- changes that point statistics upload at a **third-party server**
- code that removes copyright/origin notices, or conflicts with the project license
- noise PRs that only bump a version number, are empty commits, or are pure reformatting

---

## License

By submitting you agree that your contribution is released under the project's license. Please **do not**
submit code of unknown origin, without a license, or explicitly forbidden from redistribution (for some
repositories without a LICENSE you may learn from the approach, but do not copy the implementation).

Known redistributable reference implementations: SamTimer (MIT), Root-My-Galaxy-Payloads (Apache-2.0),
KernelSU (GPL-2.0); keep the corresponding notices in `THIRD_PARTY_NOTICES.md` when merging.
