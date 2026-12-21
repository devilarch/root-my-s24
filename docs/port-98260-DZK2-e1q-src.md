# native payloads

- `timer-dzj3-apk.c`: standard mode (`--ephemeral --allow-shell`, falls back when KSU is missing)
- `timer-dzj3-lsposed.c`: LSPosed/module mode (runs the module stage, not ephemeral)
- `offsets.h`: DZJ3 calibration constants

Build:

```bash
export ANDROID_NDK_HOME=/path/to/android-ndk-r29
./build.sh
```

Put the generated `libtimer_std.so` / `libtimer_lspd.so` into
`app/src/main/jniLibs/arm64-v8a/`.

The source is based on SamTimer (MIT); see `THIRD_PARTY_NOTICES.md` in the repository root.
