# BakaSU kernel mode (experimental)

The RootMyS24 settings card gains a **"BakaSU kernel (experimental)"** switch. When enabled, the root flow replaces
KernelSU with BakaSU's kernel module (a Samsung KDP/RKP/DEFEX-adapted build):

| Item | KernelSU mode | BakaSU mode |
|---|---|---|
| Root daemon | `cve-2026-43499-root` | `cve-2026-43499-root-bakasu` |
| late-load driver | `ksud-selected` etc. | `ksud-bakasu-dzh3` (embedded DZH3 module) |
| Manager | `me.weishu.kernelsu` | `com.resukisu.resukisu` (installed automatically) |
| Kernel | KernelSU LKM | BakaSU LKM (uapi4/35171, Samsung-adapted) |

## Verified environment

- SM-S9280 / `S9280ZCS6DZH3` / kernel `6.1.145-android14-11-3254743-abS9280ZCS6DZH3`
- Manager v4.2.0-rc3 (35171), kernel driver 35171/5, showing "working / LKM / jailbreak mode"
- Superuser access and module installation work

## Notes

- The root flow must be re-run after every boot (late-load is not persistent, same as KernelSU mode);
- **Do not open the manager's "Install/Flash" page** (it writes to boot, with a risk of bricking the device); install modules from the "Modules" page instead;
- The `selinux_hide` feature is unavailable (RKP forbids live text patching), and the log contains a
  `Failed to set feature selinux_hide` line, which does not affect usage;
- Builds/source/scripts live in a separate repository: <https://github.com/NanoTurtle1145/BakaSU-S9280>.

## Asset changes

- `assets/ksud-bakasu-dzh3`: ksud with the Samsung-adapted module embedded (4.37 MB)
- `assets/cve-2026-43499-root-bakasu`: root daemon adapted to BakaSU's package name/environment
- `assets/bakasu-manager.apk`: BakaSU Manager v4.2.0-rc3 (9.3 MB, installed automatically during the root flow)
