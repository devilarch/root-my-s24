# v3.4.0 Release Record (2026-09-27)

- **Version**: `versionName=3.4.0` / `versionCode=154` (`versionCode` = number of commits on `origin/main`; `versionName` = tag)
- **Channel**: `stable` (`-Prms24Channel=stable`, no `-beta` suffix)
- **Artifact**: `RootMyS24-v3.4.0-build154.apk` (24,929,332 bytes)
- **sha256**: `8ae77d7b1af808b0b89b536ae73de03ae345c43d98d5f2206c253c15fc806742`
- **Backup tag**: `v3.4.0`

## New features

- **Announcements (announcer)**: always shown on the home page; tap a card to open a detail page with the full text; the cross in the top-right dismisses a single one;
  "Restore all" on the detail page brings them all back at once. Content is delivered by the server's `announcements.json`,
  so changing copy or taking items down **needs no release**. The dismissed list is stored locally, "dismissing everything never loses the entry point".
- **Forum entry** (About → Community): the web version of the discussion forum. The passphrase is verified by the **server** (it stores only an HMAC,
  rate-limits by IP + install ID, and issues a short-lived signed ticket); the client holds no secret at all, and the passphrase can be rotated on the server at any time.
  Server: `forum_gate.php` (ticket exchange) + `forum.php` (self-verifying, currently a shell that can be swapped for a forum engine).

## Fixes

| Issue | Fix |
|---|---|
| Tapping the update download once does nothing, tapping again does nothing either | Make the target file name unique (a fixed name collides with `ERROR_FILE_ALREADY_EXISTS`); report enqueue failures truthfully |
| No install dialog after the download completes | The completion broadcast used to be bound to the settings page lifecycle; now the download id/sha256 is persisted + the real state is queried to finish up |
| Downloads were not verified | Verify the `sha256` in the manifest before installing, refuse to install on mismatch |
| Checking for updates always fails | `rememberCoroutineScope` uses a main-thread dispatcher + blocking OkHttp → `NetworkOnMainThreadException`, switched to `withContext(IO)` |
| Stuck at `[2/5]` forever after one successful root | The payload in `/data/local/tmp` becomes root-owned and shell overwrite/delete are both denied; now every run gets its own staging directory + self-heals as it goes |
| Shizuku gets killed during a run | Hold a partial wakelock during the run (the display still turns off, but Doze is skipped) + wake the screen as soon as the race phase ends; when Shizuku dies it automatically continues over the already-connected wireless debugging channel |
| Logs pile up on the home page | The log area moved off the home page; starting a run jumps to the log page automatically |

## Server status

- `update.php` → `3.4.0 / 154`, `size`/`sha256` match the artifact (the client verifies them)
- `announce.php` → returns the announcement list (in the backend `admin.php → 公告管理` you can add, delete, edit, sort and set the effective period)
- `forum_gate.php` / `forum.php` → deployed; `forum_secret.php` only takes effect after you generate a passphrase hash yourself

## Verification record

- Build: `./gradlew :app:assembleRelease -Prms24Channel=stable` → `versionCode=154, versionName=3.4.0`
- Server APK: `content-length: 24929332`, `sha256` matches this end character for character
- Real device: after install `versionName=3.4.0 / versionCode=154`, the app starts normally; the home page announcement is always shown,
  tapping the card opens the detail, the cross closes it, the detail page can restore all (the `fetched=4 dismissed=4` blank problem was reproduced and fixed)
- Backend: `php -l admin.php` reports no syntax errors; an authenticated render returns HTTP 200 with no PHP errors; still 401 when logged out;
  the announcement write path was verified with a no-op round trip (302 + file rewritten + endpoints still working)
