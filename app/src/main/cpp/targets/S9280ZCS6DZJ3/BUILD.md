# DZJ3 target build

Target: `S9280ZCS6DZJ3` (SM-S9280 CHC / e3q / 6.1.145).

Payload source:
- Based on the SamTimer 98260 chain; sources/complete build instructions:
  https://github.com/Reallyliked21/galaxy-s24u-dzj3-temp-root
- `offsets.h` in this directory holds the DZJ3 calibration constants; the payload is compiled against that header.

Build (NDK r29):

```bash
export ANDROID_NDK_HOME=/path/to/android-ndk-r29
$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/\
aarch64-linux-android34-clang \
  -O2 -fPIC -shared -s -Wl,--build-id=none \
  -o libtimer timer-dzj3-apk.c
```

Build parameters:
- NDK r29
- ABI arm64-v8a / API 34
- `-O2 -fPIC -shared -s -Wl,--build-id=none`

Runtime compatibility (RootMyS24 `SamTimerUserService`):
- The asset is staged to `/data/local/tmp/w/libtimer`;
- Started as `libtimer umhpipe`;
- The payload creates `/data/local/tmp/samtimer` itself and copies ksud from the shared asset path
  `/data/local/tmp/.ksud-stage`;
- UMH goes through `/system/bin/sh` + the action script built into the payload, and does not depend on the shared
  `uhexec`/`umh_action.sh`;
- Therefore the target directory only needs `libtimer`, and no extra `uhexec`/`ksud`.

Payload:
- Name: `libtimer`
- Size: 2,228,648 B
- SHA-256: `8989511991779fa0eefa68bcde0373ff36737b228a617e9e2c0851edf5386539`


## Verified

- After manual staging to `/data/local/tmp/w` the way `SamTimerUserService` does it, `libtimer umhpipe` returns `KSU_LOADED`, `kernelsu` is live, and `su` is uid 0.
