# RootMyS24 v3.8.0-alpha.2

Prerelease (alpha). On top of alpha.1 it adds **SM-F9560 (Z Fold6) DZJ1** support and corrects the previous release's judgement about the S24 FE UFEZJ6.

## New: SM-F9560 China Z Fold6 · DZJ1 (issue #61)

The community found that `F9560ZCS4DZJ1` (kernel `6.1.145-android14-11-3254009`, built 2026-10-15) and
`W9025ZCS4DZJ1` are the same kernel binary:

- reuses `targets/W9025ZCS4DZJ1/libtimer` (byte-identical to the DZJ3 payload)
- new `targets/F9560ZCS4DZJ1/libtimer`
- entry **SM-F9560 China Z Fold6 · DZJ1** (posix-cputimers 98260 / 3.2.5, `tested=true`)
- fold package: 6 entries; all/exp: 73 entries

## S24 FE UFEZJ6: the payload needs rebuilding (issue #51 follow-up)

The previous release (alpha.1) assumed the `S721BXXUFEZJ6` and `S721BXXUEEZIF` kernel layouts were completely identical and reused the r12s payload directly.
Real-device testing by the community still fails:

```
[!] safe_unlink: bad it_signal 0 (OFF_KITIMER_IT_SIGNAL wrong?)
```

Which means kallsyms/BTF sizes match but the `struct k_itimer` field layout changed, so **the payload must be recalibrated and rebuilt**.
This release keeps `targets/S721BXXUFEZJ6/libtimer` as it is (equivalent to UEEZIF); the next release will replace it with a new payload after a BTF diff.
Until that is fixed, the EZJ6 entry stays `tested=false` (all/exp only).

## EZK1 status (unchanged)

EZK1 is still temporarily intercepted for 98260 by build code: the community has confirmed EZK1 can root successfully with a calibrated SamTimer,
but RootMyS24 has no EZK1-specific target yet (waiting for boot.img / fork constants, see #53/#63).

## Other

- no other code changes; engine naming, 98260 forced guidance and the W9025/UFEZJ6 entries are the same as alpha.1
