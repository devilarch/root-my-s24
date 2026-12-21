# RootMyS24 v3.7.2

Two items: **DZJ3 promoted to verified and included in the official s24 package**, and **DZJ3 extended to the SM-S9210 (e1q)**.

## Change 1: DZJ3 promoted to verified

- `FirmwareVersion.S9280DZJ3`: `tested = false → true`
- entry manifest regenerated: s24 package 10 → **11 entries** (`S9280DZJ3` added)
- all / exp is still 70 entries (content unchanged)
- the payload itself is unchanged:
  - `app/src/main/assets/samtimer/targets/S9280ZCS6DZJ3/libtimer`
  - for calibration notes see `docs/port-98260-S9280ZCS6DZJ3.md`

## Usage

After installing the s24 package you can see **SM-S9280 China DZJ3 (One UI 8.5)** directly on the model page,
with no need to enable "untested payloads": engine 98260 UAF, KSU driver 3.2.5.

> Note: DZJ3 uses the per-target 98260 payload; if the first attempt in a boot fails, a real reboot is needed before retrying.

## Change 2: DZJ3 extended to the SM-S9210 (e1q)

The community repository [mrlihx/galaxy-s24-e1q-dzj3-temp-root](https://github.com/mrlihx/galaxy-s24-e1q-dzj3-temp-root)
verified the same DZJ3 payload on a real SM-S9210 and provided the key facts:

- `S9280ZCS6DZJ3` (e3q) and `S9210ZCS6DZJ3` (e1q) **share the same kernel image**
  (`6.1.145-android14-11-3254743`, same changelist and build time), and the 59 offsets need no changes;
- the upstream `build.sh` linked with `-shared`, producing an ET_DYN with entry 0, which segfaults when exec'd directly;
  `-pie -fPIE` is required (the DZJ3 payload in this repository is a static EXEC, so it has no such problem).

Therefore:

- new `app/src/main/assets/samtimer/targets/S9210ZCS6DZJ3/libtimer`
  (the same binary as S9280ZCS6DZJ3)
- the description of the model entry `S9280DZJ3` becomes "S24 full series · China (S9280 / S9210) DZJ3",
  selecting the target directory automatically per device build number
- DZJ3 firmware on the SM-S9210 (S24 China) is now auto-detected and works right away

> e3q already has a RootMyS24 verification record (PR #44); e1q was verified on a real device by mrlihx (same kernel, same offsets),
> but RootMyS24 itself has not yet run its own APK on an e1q device, so if it fails please report the log ID.
