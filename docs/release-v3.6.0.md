# v3.6.0

The version number jumps to 3.6.0 this time because this is not patchwork: a second privilege-escalation engine was added.

## 0x00 New: 98260 UAF engine

Besides the original GhostLock (CVE-2026-43499), there is now one more engine:

**CVE-2026-98260** (`exec: Cleanup POSIX timers right after de_thread()`, posix-cpu-timers UAF).

- The model selection page gains an "escalation engine" tab: `GhostLock 43499` / `98260 UAF`
- **SM-S9280 `S9280ZHU6EZIF` (One UI 9.0 / 6.1.162)** uses 98260 UAF by default and has already obtained root on a real device
- Chain: timer UAF → pipe read/write → forged workqueue → `call_usermodehelper` → uhexec → late-load
- It writes no cred and does not touch the KDP/RKP/DEFEX credential protection
- The exploit runs inside the persistent Shizuku UserService process, so backgrounding the App does not affect it

The implementation references [SamTimer v1.3](https://github.com/RiosWesley/SamTimer), but the assets, driver and flow were all
repackaged and calibrated in our own way (the ksud inside the package is the 3.2.5 ephemeral patched build).

## 0x01 Driver: the difference between 3.2.5 and 3.3.0

EZIF defaults to **3.2.5**: late-load runs with `--ephemeral`, which only loads the module, does not write `/data/adb` and does not run the module stage,
so it **does not open the KSU manager automatically and does not soft reboot**.

3.3.0 is kept as an experimental option: it can root, but its stock ksud does not support ephemeral and will `am start` the manager and soft reboot once
(a framework restart, harmless). Choosing it shows a red warning —— do not ignore it.

## 0x02 Other changes

- The "KSU driver version" and "escalation engine" tabs on the model page moved into the list and now scroll together with the model list (they used to hold half the screen)
- The home page payload tag now reflects the actual engine, no longer presenting EZIF as the 43499 payload
- The SamTimer chain handles `parking without reap` the way the upstream experience suggests: pause on detection and prompt for a reboot/re-run
- Privacy policy page (Settings → Privacy) / built-in Markdown rendering

## 0x03 Known issues

- When the 98260 UAF fails, only a reboot clears the state; do not run it repeatedly within the same boot
- The 3.3.0 DDK build (with the embedded DZH3 module) panics immediately on load on EZIF, do not use it
- The EZIF 3.3.0 driver cannot do ephemeral: the soft reboot it triggers kills the exploit process parked by 98260,
  and without that process "holding the page" a hard reboot may follow directly. **Use 3.2.5 with the 98260 engine** (no soft reboot)

NanoTurtle,2026/11/07
