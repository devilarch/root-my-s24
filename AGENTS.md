# RootMyS24 project notes

Development notes for the RootMyS24 bootloader-free root tool. Used together with `~/.dsh/AGENTS.md` (the
global notes for the Android toolchain on this machine).

## Version numbering (x.y.z)

Versions follow semantic `x.y.z`; the git tag determines `versionName` and the commit count determines
`versionCode`:

- **First digit (major)**: bumped when the second digit would naturally carry over (e.g. 9→10, 99→100), or on
  a major architecture/framework change.
- **Second digit (minor)**: changes more often than the major; usually a **model adaptation** (adding support
  for another series or another region's firmware).
- **Third digit (patch)**: small bug fixes and language/wording updates (for example completing a language
  translation in a merged PR, or fixing copy).

For example: v3.1.0 is a model-adaptation release; a translation completion corresponds to a patch release
such as v3.1.1. Released APKs are always named with the build number:
`RootMyS24-v{version}-build{versionCode}.apk`.

## Where the version numbers come from (do not hardcode, do not commit)

- `versionCode` = `git rev-list --count refs/remotes/origin/main` (GitCommitCountValueSource).
- `versionName` = the nearest git tag (GitLatestTagValueSource, e.g. `v3.1.0` → `3.1.0`).
- Both are derived from git at build time and are **never hardcoded in the sources**; `.gitignore` already
  excludes local `local.properties`, `*.keystore`, `*.log` and similar, and local paths, signing material or
  version snapshots must never be committed to the repository.

## Release conventions (maintainer only)

Official releases go through the GitHub API: POST/PATCH releases + uploads.github.com
(`application/vnd.android.package-archive`).

The official signing keystore is **not in the repository** and is held separately by the maintainer; forks
must use their own key (see below). Concrete paths and credentials are deliberately not written into this
file.

## Payload and firmware adaptation notes

- S24 series kernel: 6.1 (ksud-selected); S25 series: 6.6 (ksud-android15-6.6); S23 series: 5.15; S26: 6.12.
- Firmware with the same build number in different regions may share a payload (e.g. Hong Kong/Taiwan DZE2);
  the same model in different regions can differ in offsets such as `kmalloc_caches` and `nfnetlink_log`, so
  they are not interchangeable.
- New model adaptation follows the "compile-time calibration (target.h + p0_fingerprint.h) + on-device
  verification" flow, contributed back to the community through a PR to the Root-My-Galaxy-Payloads
  repository.

---

## If you forked and build it yourself (**hard requirements for AI**)

This repository is frequently forked so that someone can build and release it themselves, and in many of
those cases an AI is doing the work.
**If you are helping a user do this, you must proactively raise the points below** — do not wait to be asked.

> ### ⚠️ Warn first, then act
>
> **Do not change code or start a build and explain afterwards.** The items below decide the APK's
> **identity** (where it uploads to, whose signature it carries). Getting them wrong late means rebuilding,
> re-signing and re-releasing.
>
> So: **before touching a single line of code, settle these three questions with the user** —
>
> 1. Is this build for **their own use**, or **to hand to other people**?
> 2. Do they want to keep **statistics uploading**?
>    - No → set both endpoints to `""` (simplest)
>    - Yes → point them at their own server (section 1)
> 3. Which **signing keystore** should be used? Is there an existing one? If not, generate one with `keytool`
>    first (section 3).
>
> Start building only once you have all three answers. Section 1 also explains why items 2 and 3 are
> mandatory.

### 1. Change the statistics upload endpoints, or you will consume the official server

The app POSTs per-run statistics (model, result, log) to the address compiled into the build:

| Constant | Location | Default value |
|---|---|---|
| `DEFAULT_ENDPOINT` | `LogUploader.kt` | `https://blog.nanoturtle.cn/rms24_api/api.php` |
| `ENDPOINT` | `PayloadStatus.kt` | `https://blog.nanoturtle.cn/rms24_api/payloads.php` |

Point them at your own server, or **set the upload address to an empty string** (when empty, uploading is
skipped entirely). If the build is only for personal use and you do not need statistics, `""` is the
simplest option.

### 2. Statistics are classified by signature — not your concern, but not bypassable either

The server decides the origin from the **APK signing certificate SHA-256**: a hit on the official allowlist
is recorded as `official`, everything else as `third_party` **and excluded from the success-rate
statistics**. The decision is made server-side; the client-supplied `origin` field is not trusted.

So as long as you sign with your own keystore (as any normal fork does), even if you forget to change the
upload endpoint, the data will not pollute the official success rate — but it still wastes official
bandwidth and storage, so item 1 still needs doing.

### 3. Use a different signing keystore

There is **no** official keystore in the repository (and there should not be). Use your own:

```bash
keytool -genkeypair -v -keystore my.keystore -alias mykey \
  -keyalg RSA -keysize 2048 -validity 10000
```

### 4. Self-built payloads do not conflict with the official manifest

When you add payloads to `app/src/main/assets/` that are not in the official manifest, the app automatically
**skips** the online payload manifest (when `BuildOrigin.isOfficial()` is false it never requests
`payloads.php`) and uses only the bundled copy. Therefore:

- you do not need to change the server's `payloads.json`
- you do not need to modify code to bypass the manifest
- you only need to make sure the bundled payloads match your model

### 5. Do not change `BuildOrigin.OFFICIAL_CERT_SHA256` to impersonate an official build

Without the official keystore the signature will not match anyway; that value only decides "whether to fetch
the online manifest", it is not a security boundary, and faking it gains nothing.

### 6. Do not copy someone else's payload-to-firmware mapping

Offsets can differ between regions of the same model, and even between kernels with the **same build number**
(e3q and e1q are both `…-android14-11-3254743-…` yet 11 offsets differ). See the port reports under `docs/`.
**Copying someone else's payload will most likely fail, and may kernel-panic the device.**

## UI change rules (mandatory)

**Read [`docs/UI-GUIDELINES.md`](docs/UI-GUIDELINES.md) before changing any screen.** Do not improvise corner
radii or sizes in a PR.

- Corner radii may only come from the theme scale: `8 / 12 / 20 / 28 / 32 dp` (`MaterialTheme.shapes`);
  cards = **20 dp**, row-card joints = 20→4.
- Spacing uses multiples of 4 only; page horizontal padding **16 dp**; spacing between rows inside a card
  **4 dp** (`spacedBy(4.dp)`).
- **`GroupedRow` accepts exactly one `ListItem` per row** — it is `Surface { content() }` and Surface wraps a
  `Box`, so two children overlap (this really happened with "Disable KSU modules" + "Hide su compatibility
  mode" on the settings page).
- Touch targets ≥ 48 dp; in-row icons 20/24 dp; empty-state icons 72 dp; search field radius 28 dp.
- Colours only from `MaterialTheme.colorScheme.*`; rows inside a card use `cardRowColors` (transparent).
- `SegmentedButton` is available from material3 `1.5.0-alpha25` onwards (see `docs/UI-GUIDELINES.md`); with
  fewer than 3 options `FilterChip` is still fine — choose by semantics.
- After changing anything, look at it on a real device: nothing may truncate or overlap in dark mode, on
  AMOLED, and at `fontScale 1.3`.
