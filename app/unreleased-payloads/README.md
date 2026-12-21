# unreleased-payloads

Payloads that have been calibrated but have **not yet passed on-device verification** are staged here and are not packed into the Release APK's `assets/`.

## Current contents

| File | Description | Status |
|---|---|---|
| `cve-2026-43499-dze2-xaa` | United States S926U1 (e2q / XAA) DZE2 standalone payload, 104,128 B; calibration see `docs/dze2-xaa-target-complete.md` (issue #10) | Pending on-device verification on S926U1 |

## Restore steps (after passing on-device verification)

1. `git mv app/unreleased-payloads/<文件> app/src/main/assets/cve-2026-43499-dze2-xaa`
2. In `RootViewModel.kt`, uncomment the `S926U1DZE2(...)` entry (see the note above that entry),
   and set `tested` to `true` as needed;
3. (Optional) Update the `server/payloads.json` entry accordingly;
4. Build the release version and verify that `assets/cve-2026-43499-dze2-xaa` exists inside the APK.
