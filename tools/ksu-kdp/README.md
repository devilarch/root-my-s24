# ksu-kdp: KernelSU 3.3.1 + Samsung KDP patch (experimental)

A 3.3.x driver for devices that need module stage / soft reboot without a real reboot.

## Patch sources

The two patches under `patches/` come from the community project
[Reallyliked21/dzj3-ksu-331-kdp](https://github.com/Reallyliked21/dzj3-ksu-331-kdp):

| File | Purpose |
|---|---|
| `0001-samsung-kdp.patch` | KDP/RKP/DEFEX compatibility layer (kprobe hook `task_defex_enforce`, `no_patch_text`, late-load staging, etc.) |
| `0002-soft-reboot-module-effective.patch` | Changes `soft_reboot()` to "re-run post-fs-data + service + restart zygote", so there is no real reboot on KDP |

License: KernelSU GPL-3.0; the patches themselves state upstream that they originate from BakaSU's Samsung patch (MIT). Keep `LICENSE` and this section's notice when distributing.

## Build

`.github/workflows/ksu-kdp.yml` (manual dispatch):

1. Pull KernelSU `v3.3.1`;
2. Apply the two patches;
3. Build the LKM with the DDK image `ghcr.io/ylarod/ddk-min:android14-6.1-20260313`,
   setting `kernel.release`/`UTS_RELEASE` per target, and add the `module_layout` CRC `0xea759d7f` to `__versions`;
4. Embed the LKM into ksud, cross-compile aarch64 with cargo;
5. Artifacts: `lkm-<target>` / `ksud-<target>`.

## Why only one ksud is needed

KernelSU v3.3.1's late-load goes through `ksuinit::load_module()` (user-space relocation + `init_module`);
when vermagic does not match, it **extracts the target vermagic from the kernel log, rewrites the module in memory and retries**;
the `module_layout` CRC has already been patched at build time to the Samsung kernel's value.
Therefore builds for the same KMI (`android14-6.1`) (DZJ3 / One UI 9) can share a single ksud.

App-side counterpart asset: `app/src/main/assets/samtimer/ksud-331-kdp` (the `ksud-331-kdp` option).

## Companion manager

Official **KernelSU v3.3.1** (driver 32680). Not interchangeable with the 3.2.5 / 3.3.0 managers.

## Risks

- Experimental feature: it loads a self-compiled kernel module, and a failure may panic/reboot
- Until it is verified on-device on targets other than DZJ3 (One UI 9), do not treat it as the default driver
