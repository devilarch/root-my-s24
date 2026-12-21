# GitHub Actions release pipeline

`.github/workflows/release.yml` builds signed per-flavor APKs and can optionally create a GitHub Release.

## Triggers

| Trigger | Behavior |
|---|---|
| push tag `v*` | Build automatically + create a Release; a tag containing `-` (e.g. `v3.5.5-beta.240`) → pre-release, a bare version number (`v3.5.5`) → stable |
| Manual `workflow_dispatch` | Specify `channel` / `flavors` / whether to publish / the release tag |

## Required repository secrets

Location: repository Settings → Secrets and variables → Actions → Repository secrets.

| Secret | Contents |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | base64 of `s9280.keystore` (`base64 -w0 s9280.keystore`) |
| `ANDROID_STORE_PASSWORD` | Keystore password |
| `ANDROID_KEY_ALIAS` | Key alias |
| `ANDROID_KEY_PASSWORD` | Key password |

> For local builds these values live in `~/.gradle/gradle.properties`; in CI the workflow appends them to the project's `gradle.properties`,
> and they are destroyed with the runner once the build finishes, so they never enter the repository.

## Build parameters

- JDK 21, Android SDK `platforms;android-37.0` + `build-tools;37.0.0` + NDK `29.0.14206865`
- CMake comes from `pip install cmake ninja` (the project requires ≥ 3.29.8)
- `versionCode` = `git rev-list --count origin/main`, `versionName` = latest stable tag + (channel suffix)
  → CI must use `fetch-depth: 0`, which the workflow already handles
- Default release set: `all,s24,fold,exp` (matching `tools/release_flavors.py`)

## Artifacts

`dist/RootMyS24-v<ver>-build<code>[-<flavor>].apk` + `dist/SHA256SUMS.txt`,
kept as an Actions Artifact for 14 days; when publishing they are also uploaded to the GitHub Release.

## Interactive script

```sh
python3 tools/ci_release.py            # 菜单：构建 / 构建+发布 / 打 tag / 刷新状态 / 下载产物
python3 tools/ci_release.py --status   # 查看最近运行
python3 tools/ci_release.py --build --channel beta --flavors s24
python3 tools/ci_release.py --tag v3.5.5          # 打 tag 并推送（自动发布）
python3 tools/ci_release.py --download latest      # 下载最近 run 产物到 dist/
```

The token is read from `~/.config/dsh/github.token` and never logged; artifact downloads automatically handle
GitHub's 302 signed redirects (the redirected blob URL must not carry Authorization).

## Relationship to the local release script

`tools/release_flavors.py` remains the **primary release path** (it also uploads to the server's `dl/` and writes `latest.json`;
downloads in mainland China go through a mirror). GitHub Actions is the backup/verification path: artifacts can be downloaded and Releases can be published independently.
Server upload is not part of CI (it needs SSH credentials); if it is needed later, add `RMS24_SSH_*` secrets and extend the workflow.

## nightly (daily build)

`.github/workflows/nightly.yml` automatically builds an **unpublished** artifact from `main` every day, to catch a broken main as early as possible:

| Item | Value |
|---|---|
| Trigger | Daily at **19:30 UTC** (= 03:30 Asia/Shanghai the next day) + manual `workflow_dispatch`<br>Avoiding the top of the hour: GitHub schedules are most congested on the hour, and runs have been measured to slip by hours |
| Channel | Fixed to **`nightly`** (versionName like `3.6.4-nightly.307`; dispatch can switch to alpha/beta) |
| Build | Two release flavors by default, `s24,all` |
| Signing | With secrets → official keystore; without → **debug signing** plus a warning (forks can still run it, they just cannot distribute it) |
| Artifacts | `dist/RootMyS24-nightly-<YYYYMMDD>-<sha8>-v<ver>-build<code>[-flavor].apk` + `SHA256SUMS.txt` |
| Publishing | **Rolling pre-release**: the tag/release name is always `nightly`, deleting the old one and creating a new one each time (prerelease + attached APK); the `v*` prefix does not trigger `release.yml` |
| Retention | Actions Artifact for 7 days; the `nightly` release is overwritten daily (it does not consume stable release history) |

Local equivalent smoke-test command:

```sh
./gradlew :app:assembleS24Release -Prms24Channel=nightly
# versionName 形如 3.6.4-nightly.307-s24

# 渠道白名单（build.gradle.kts 校验，写错会直接构建失败）：
#   stable / alpha / beta / nightly
```

> The nightly versionName carries `-alpha.<commit count>`, distinguishing it from stable/pre-release versions; if the alpha number looks wrong, first check
> whether the most recent tag was actually pushed (the base version comes from the tag).
