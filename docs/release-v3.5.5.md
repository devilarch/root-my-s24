# v3.5.5

## This release: success-rate fix

The previous release (build 232/233) accidentally changed `EXPLOIT_ATTEMPTS` to 1, dragging the success rate from around 70% down to 0–20%.
The server data shows it clearly:

| Version | Internal attempts | EZIF success rate |
|---|---|---|
| v3.5.2-beta.227 (and earlier) | 1/30 | 76–100% |
| v3.5.3 / v3.5.4 (232/233) | 1/1 | 0–20% |

This release restores 30 internal attempts. Hitting 43499 inherently relies on retrying inside the payload, and most successful cases land on
attempt 3–7, so giving it only one chance is basically a lottery.

## 0x01 Payload updates

- The SM-S9280 (China/Hong Kong EZIF) payload is updated to the build verified working on 2026-11-04
  (sha256 `62d50ee4…`, that run got root on attempt 3/5 of 43499)
- The shared payload for each flavor was updated in sync

## 0x02 Privacy policy

- New in-app "Privacy policy" page (Settings → Privacy / About → next to the must-read guide)
- The content is the same one as `docs/PRIVACY.md` in the repository, explaining the three log-sharing modes, the install ID and what the IP address is used for
- It ships a lightweight Markdown renderer of its own, with no third-party dependency

## 0x03 Other

- New GitHub Actions release pipeline (signed build + Release)
- The SELinux switch in settings now uses in-process su from the App (left over from the previous release)

## Known issues

- The server has blocked log uploads from build 232/233, and historical logs from the old versions have been cleaned up (backups kept)
- Per-model support progress follows the model table in the README
