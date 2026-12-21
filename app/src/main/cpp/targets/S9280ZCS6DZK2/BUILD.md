# DZK2 98260 target build (e1q verification source)

Source: https://github.com/mrlihx/galaxy-s24-e1q-dzj3-temp-root (`native/timer-dzj3-apk.c` + `native/offsets.h`; its README states that S9210ZCS6DZK2 has been verified successfully on a real device).
The e1q/e3q DZK2 kernels differ by only 0x3b across 7 rodata symbols, so they share a single `libtimer`.

Build (NDK r29, PIE executable):

```bash
aarch64-linux-android34-clang -O2 -fPIE -fno-stack-protector \
  -Wno-unused-result -Wno-incompatible-pointer-types \
  -pie -s -Wl,--build-id=none -o libtimer timer-dzj3-apk.c
```

- `libtimer`: 61,560 B (PIE dynamic executable, interpreter `/system/bin/linker64`)
- Key constants: timer site 0x8193520, cred site 0x80e5158, task site 0x80ac27c, umh work 0x80d3a88
- Calibration report: `docs/port-98260-DZK2-e1q.md`
