# Per-Series Packaging (separate builds)

A single package is about 48 MB, of which **58.7 MB is KSU drivers** and 5.7 MB is cve payloads — yet any single device only
uses **one driver + a few payloads** out of all that. This approach compiles the same codebase into multiple APKs by device series + **tested status**,
and puts multiple installers in one release.

## 1. Release three builds

| flavor | contents | size | version name |
|---|---|---|---|
| `all` | all payloads and drivers (= the original full package, backward compatible) | 48.3 MB | `3.5.2-beta.224` |
| `s24` | S24 series **tested** payloads + matching drivers | **8.6 MB** | `3.5.2-beta.224-s24` |
| `fold` | foldables' **tested** payloads + matching drivers | **5.9 MB** | `3.5.2-beta.224-fold` |
| `exp` | all payloads + **the "untested payloads" switch enabled by default** (for testers) | 48.3 MB | `3.5.2-beta.224-exp` |

- `versionCode` / `applicationId` are identical across all series, with the same signing → **they can be installed over each other**
  (`all` ↔ `s24` ↔ `exp` upgrade directly, no uninstall needed).
- **`s25` / `s23` / `s26` / `w` are not released for now**: these series currently have **no tested payloads at all**,
  so their packages would contain no payloads. They will appear automatically once tested entries exist (server `payloads.json` marked `tested=true`).

> All three channels are kept on the server (`all` / each series / `exp`), so switching/rolling back is easy if something goes wrong.

## 2. How "tested" is decided

Snapshot the same semantics the App uses at runtime (`isTested()`) **at build time**:

- `tested = true` in the server's `payloads.json` takes priority;
- if the manifest has no such entry → fall back to the code default in `RootViewModel.FirmwareVersion`.

The snapshot is written to `app/tested_payloads.json` (committed to the repository). To refresh:

```sh
python3 tools/split_assets.py --refresh-tested   # 从服务端拉最新状态并重新分发
```

> Current snapshot result: **4 of 61 entries are tested** (`DZF2` / `S9210DZI1` / `S928BEZIF` / `F741NDZE1`),
> so only `s24` and `fold` have official series packages.

## 3. How assets are split

`tools/split_assets.py` derives which assets each flavor needs from the entries in `RootViewModel.FirmwareVersion`,
and distributes them to `app/src/<flavor>/assets/` (hard links, no extra disk usage; the script is idempotent):

```
app/src/main/assets/        全系列共用：root helper、许可证、旧默认载荷
app/src/<flavor>/assets/    该 flavor 专属的载荷 + 驱动
app/src/exp/assets/         与 all 相同（全量），区别只在默认开关与版本后缀
```

Special rules (the `EXTRA_ALL` in the script): `ksud-czb2/dzf2/dzh3-32601` (the dedicated drivers named in the server's `ksu` option),
the BakaSU trio, and DirtyFrag's 5.10 LKM — they only ship with `all` and `exp`,
because `KsuOption.asset` is "the asset name inside APK assets", so they must be bundled.

## 4. Runtime behavior

- **`PACKAGED_ENTRIES`**: `split_assets.py` generates `app/series_entries.json`, and Gradle injects the comma-separated
  entry names per flavor; the App uses it to filter the firmware list — **any entry that appears in the list is guaranteed to have a matching payload in the package**.
- `exp` flavor: `BuildConfig.SERIES == "EXP"`, `untestedPayloadsDefault = true`,
  so the "untested payloads" switch is on by default and testers don't have to enable it manually in settings.
- If a series package is installed on the wrong series, the top of the firmware selection page shows a clear warning (`firmware_wrong_series_pack`).

## 5. Build and release

```sh
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk

# 发布集合（产物在 app/build/outputs/apk/<flavor>/release/）
./gradlew :app:assembleAllRelease :app:assembleS24Release \
          :app:assembleFoldRelease :app:assembleExpRelease -Prms24Channel=beta

# 一键发布：构建 → 校验版本/后缀/签名 → 同一个 GitHub release 多资产
#           → 上传 APK 与 latest.json 到服务器 dl/
python3 tools/release_flavors.py --channel beta --dry-run   # 只构建+校验+生成清单
python3 tools/release_flavors.py --channel beta             # 正式发布
```

Artifact naming:

```
RootMyS24-v<版本>-build<code>.apk          （all，保持旧命名）
RootMyS24-v<版本>-build<code>-s24.apk
RootMyS24-v<版本>-build<code>-fold.apk
RootMyS24-v<版本>-build<code>-exp.apk
```

## 6. Update channels

- Client: `UpdateChecker` requests `update.php?series=<BuildConfig.SERIES in lowercase>`.
- Server `update.php`: the manifest supports a `channels` map; if the requested series doesn't exist → fall back to `all`;
  an old-format manifest → returned for any series (backward compatible); the `series` parameter is first sanitized with `^[a-z0-9]{1,12}$`;
  `size` is computed server-side in real time.
- `latest.json` looks like:

```json
{ "versionName": "...", "versionCode": 224,
  "channels": {
    "all":  { "file": "...-build224.apk",      "sha256": "...", "mirror": "..." },
    "s24":  { "file": "...-build224-s24.apk",  "sha256": "...", "mirror": "..." },
    "fold": { "file": "...-build224-fold.apk", "sha256": "...", "mirror": "..." },
    "exp":  { "file": "...-build224-exp.apk",  "sha256": "...", "mirror": "..." }
  } }
```

## 7. TODOs

1. **CI validation**: add a `split_assets.py --check` step to prevent forgetting to redistribute/refresh the tested snapshot after adding payloads.
2. **Server `dl/` size**: each version adds 4 APKs (about 110 MB), so old versions need periodic cleanup.
3. Once `s25/s23/s26/w` have tested entries, add the corresponding flavors to `RELEASE_FLAVORS`.
