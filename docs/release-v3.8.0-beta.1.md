# RootMyS24 v3.8.0-beta.1

beta prerelease. **Withdraws the wrong conclusion and interception of v3.8.0-alpha.4**, restoring the normal usable state.

## Withdrawn: the "fixed" judgement after China DZJ3 was wrong

alpha.4 added a hard interception based on "98260 / 43499 are both fixed after China DZJ3", and deleted the alpha.4 Release.
That conclusion **does not hold**:

- the `S9280ZCS6DZK2` boot.img was actually downloaded (boot.img.lz4 extracted from the partial-zip) and compared function by function against DZH3 (6.1.145 / 3254743)
- the call order and futex/rtmutex paths of `do_timer_create`, `prepare_creds`, `dup_task_struct`, `exit_itimers`, `posix_cpu_timers_exit(_group)`
  and `begin_new_exec` are **all byte-for-byte identical**
- the only visible change is Samsung dma-buf hardening; DZK2 is just a rebuild with different offsets
  (timer `0x8193520`, cred `0x80e5158`, task `0x80ac27c`)

This release therefore removes the "everything after China DZJ3 is intercepted" logic and UI hint.
Whether DZK2 is really exploitable needs real-device verification; a dedicated target is being prepared and is not part of this beta.

## Included in this release

- **EZK1 support** (calibrated from the `S928U1UES6EZK1` boot.img: three call sites +0x1c)
  - targets: `S928BXXS6EZK1`, `S928WVLU6EZK1`, `S928U1UES6EZK1`, `S928USQU6EZK1`
  - entry `S928BEZK1` (untested, all/exp)
- **SM-F9560 China Z Fold6 · DZJ1** (reuses the W9025/DZJ3 payload, tested)
- **W9025 China 心系天下 W25 · DZJ1** (issue #58, tested)
- **S24 FE Europe S721BXXUFEZJ6** (untested, all/exp; the payload still needs a BTF diff rebuild)
- official engine name **posix-cputimers 98260** (SamTimer is only an implementation reference)
- 98260 forced guidance: detection recommends 98260 but GhostLock is selected → intercepted before starting

## Known issues

- DZK2: code analysis shows it is not fixed; awaiting real-device verification before deciding on target/interception
- S24 FE UFEZJ6: `OFF_KITIMER_IT_SIGNAL` mismatch, the payload needs rebuilding
- SM-M566B: boot.img obtained, awaiting calibration
- EZK1: target moves to tested after real-device feedback
