# S24 FE (r12s) 98260 target build

Standard procedure (redone 2026-12-19):
- Kernel: S721BXXUFEZJ6 boot.img (the same `6.1.162-android14-11` r12s as UEEZIF)
- `vmlinux-to-elf`: 115,697 symbols; the key symbols and the 3 kmem_cache_alloc sites match `offsets.h`
  (timer site 0x8194fe0 / cred site 0x80e5e70 / task site 0x80acb7c)
- BTF: `k_itimer` (it_signal 0x60), `signal_struct.posix_cputimers` 0x120, and cred/task/pipe/workqueue are completely identical to EZIF
- Build:
```bash
aarch64-linux-android34-clang -O2 -static -pthread -s -Wl,--build-id=none \
  -DRMS_PHYS_SCAN=1 -o libtimer timer_fe.c
```
- libtimer: 464,544 B, sha256 `07922da89ca6854b0a021143…`
- **Fix**: `rms_find_kphys()` previously scanned with 2MB alignment and read `LINEAR_MAP_BASE+p`, whereas the `system_unbound_wq`
  variable is at `.data` offset `delta=0x22eac58` and the S24 KASLR slide is 64KB-aligned → changed to a 64KB step,
  reading `LINEAR_MAP_BASE + base + delta`, and setting `g_kphys_base = base` on a hit
- Status: untested (all/exp), pending verification by FE users (issue #51)
