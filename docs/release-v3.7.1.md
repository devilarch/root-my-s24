# RootMyS24 v3.7.1

Fixes the **payload packaging problem** in 3.7.0: the model entry manifest (`app/series_entries.json`) had not been
updated with new entries since 10-26, so the official series packages of 3.7.0 were missing 9 entries, and DZJ3 / S24 FE were not even visible at all.

## Fixes

### Entry manifest regenerated

Regenerated `app/series_entries.json` from the `FirmwareVersion` enum (following the same rule:
verified → its series package + all/exp; unverified → all/exp only):

| Package | 3.7.0 | 3.7.1 | Restored |
|---|---|---|---|
| s24 | 4 | **10** | S921EDZIF, S9280EZJ1, S928BEZJ1, S928BEZJB, S9260TW_DZE2, BYH7, CZA1 and others |
| fold | 1 | **5** | F9560DZH5, F956NEZIH, F966BBZG3 and others |
| w | 0 | **2** | W9025DZH5, W9025DZG3 |
| all / exp | 62 | **70** | every entry (including unverified payloads such as **S9280DZJ3**, **S721BEZIF**) |

### Payload assets completed

Copied the missing payloads into the matching flavor asset directory according to the entry references:

- s24: `cve-2026-43499-byh7`, `cve-2026-43499-cza1`, `cve-2026-43499-dze2`
- fold: `cve-2026-43499-F966BXXSBBZG3`, `cve-2026-43499-S928BXXU6EZIF`
- w: `cve-2026-43499-W9025ZCS4DZG3`

`S9260CZC1` is an entry exclusive to the gamma one-to-one channel and stays only in the gamma package (not in all/exp).

## About the DZJ3 payload

The 98260 payload for DZJ3 (SM-S9280 China DZJ3) was always in the repository:

- target payload: `app/src/main/assets/samtimer/targets/S9280ZCS6DZJ3/libtimer`
- calibration notes: `app/src/main/cpp/targets/S9280ZCS6DZJ3/{offsets.h,BUILD.md}`

It is marked `tested = false` (manual staging by the community succeeded, unverified inside the App), so per the packaging rule it only goes into
the **all / exp** package, not the official series packages. The problem in 3.7.0 was that the manifest had not been updated and they were not even listed in all/exp;
from 3.7.1 on they can be selected normally in all/exp and used after enabling "untested payloads".
