# v3.6.3

This release is mainly about the "feedback loop" and wrapping up the 98260 path.

## 0x00 Run log: local archive + log ID

Previously logs lived only in memory and vanished as soon as the App was killed or restarted, so users giving feedback had nothing they could reference (the server link was visible only to us).

Now every run wraps up with:
- the log of that run written to the local `filesDir/runlogs/<时间戳>_<编号>.log`, keeping the latest 30
- a short ID allocated (at the time, the first 8 characters of the RUN-ID, e.g. `3fa9c1d2`; **the scheme has changed**, see v3.6.4+: it now takes 8 digits of the trailing milliseconds so every run is unique)
- one extra line in the log: `◆ 本地日志编号: xxxxxxxx`

The run log page gains:
- a **"Copy ID"** button
- a **"Local history (N)"** card: expanding it lists the latest 10 (ID / time / result), each of which opens the full log and copies the ID

From now on, feedback only needs the ID, no server link required.

## 0x01 "Disable KSU modules" now works on the 98260 path

issue #35: the switch was only implemented on the GhostLock(43499) path, so on the 98260 path it was never read, i.e. effectively off.

The current approach:
- AIDL gains `setDisableModules(boolean)`, and UserService writes a marker file
- the action script renames `/data/adb/modules` and `modules_update` to `*.rms24bak` **before** `ksud late-load` (in the UMH root context) and restores them after late-load
- no files are lost, the modules just are not loaded for this session

## 0x02 3.2.5 path finally confirmed

Confirmed on a real device (SM-S9280 EZIF):
- 3.2.5 + ephemeral: root works normally
- a soft reboot no longer becomes a hard reboot
- after a soft reboot, Vector / Zygisk load normally

3.3.0 is still an experimental tier: the stock module occasionally causes a system_server crash loop on 6.1.162 → RescueParty → whole-device reboot; not recommended with the 98260 engine.

## 0x03 Other

- README reorganised (engine first, latest-version section, BakaSU moved down, driver notes corrected)
- new banner (Swiss 21:9, 2100×900)
- GitHub issue template: bug reports must include the "log ID", and success-report fields are aligned with the model table
- EZJ1 (S9280ZHS6EZJ1 / S928BXXS6EZJ1) shares kernel build `34343818` with EZIF, so 98260 + 3.2.5 works

NanoTurtle,2026/11/10
