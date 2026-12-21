# v3.6.4-beta.1 (prerelease)

This is a **prerelease of v3.6.4**, for users willing to help with verification. It is not a stable release.

## 0x00 Two things to focus on

1. **issue #35: does "disable KSU modules" work on the 98260 path?**
   Use the eSIM module that causes the panic (or a home-made test module whose service.sh writes a file):
   - enable "Disable KSU modules" → run once with 98260 + 3.2.5
   - the log should contain `module disabled: /data/adb/modules/<id>`
   - the module's service.sh **should not** be executed
   - after verifying, remember to re-enable the module by hand in the KSU manager (the disable marker is persistent)

2. **DZJ3 target (PR #44 / issue #40)**
   SM-S9280 China `S9280ZCS6DZJ3` (6.1.145):
   - the model page should show a DZJ3 entry (`tested=false`; you must enable "enable untested payloads" in settings)
   - run it once and post the run log ID to issue #40
   - once it succeeds, `tested` will be flipped to `true`

## 0x01 Changes in this release

- **98260 per-target payload support**: `samtimer/targets/<TAG>/libtimer` takes precedence over the shared payload (AIDL `setTargetTag`)
- **First per-target target: S9280ZCS6DZJ3** (calibrated by community member Reallyliked21, verified by manual staging on a real device, pending verification inside the App)
- **#35 fix**: disabling KSU modules now writes a persistent `disable` marker into the module directory (no more mv/restore), and the log distinguishes by driver version (3.3.0 no longer falsely claims ephemeral)
- EZJ1 confirmed on a real device: `S928BXXS6EZJ1` works with 98260 + 3.2.5 (added to the model table)
- CONTRIBUTING gains the 98260 per-target adaptation flow; the issue template now requires the log ID

## 0x02 Notes

- `versionName` carries `-beta.<versionCode>`; stable releases are still the bare version number
- 98260 is unchanged: only one run per boot; the 3.3.0 driver is unstable on 6.1.162, do not use it
- If you hit a problem, please post the run log ID (run log page → "Copy ID")

NanoTurtle,2026/11/14
