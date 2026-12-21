# Run-log success-rate summary (2026-11-16)

> Data source: the collection service's `run_logs` table; window **last 45 days**; filtering out `source <> 'manual'` (manually uploaded diagnostic logs are not counted)
> and `origin <> 'third_party'` (unofficially signed packages are not counted).
> The unit of statistics is **build number + engine**, and "one machine retrying repeatedly" is kept separate from "multiple machines": the primary metric is
> **the number of distinct installs that ever succeeded** (`ok_installs`), not the run count — 98260's "only one run per boot"
> and GhostLock's "24-30 attempts per round" both distort the run count.

## Qualification rules

For a "build number + engine" combination to be marked **tested**, all of the following must hold:

1. **≥ 3 distinct installs** succeeded within the last 45 days (excluding one machine inflating the rate);
2. Whole-round success rate ≥ 40% (GhostLock) / ≥ 50% (98260);
3. Achievable with a payload that genuinely exists in the app and is selectable for that build (not by hand-modifying a package);
4. A device-model entry or a shared entry exists that can carry it (otherwise add the entry first).

Counter-example: `S9260ZHU6EZIF` has 5 successful installs but a whole-round success rate of only 3.7% (134 runs) — a typical
"lucky hit", so it is not marked tested.

## 98260 engine (posix-cpu-timers)

| Build number | Distinct installs | Successful installs | Runs | Successes | Whole-round success rate | Verdict |
|---|---|---|---|---|---|---|
| S928BXXS6EZJ1 | 24 | **22** | 97 | 53 | 54.6% | Tested (EZJ1, 98360 engine) |
| S9280ZHU6EZIF | 5 | **5** | 18 | 13 | 72.2% | Tested (EZIF) |
| S9210ZHS6EZJ1 | 6 | **6** | 12 | 9 | 75.0% | Same kernel 34343818, covered by the EZJ1 entry |
| S9280ZHS6EZJ1 | 5 | **4** | 24 | 12 | 50.0% | Tested (EZJ1) |
| S928BXXU6EZIF | 8 | **7** | 18 | 12 | 66.7% | Tested (Europe EZIF) |
| S921EXXU3DZIF | 2 | 2 | 20 | 11 | 55.0% | Tested (S921E DZIF, sample on the small side) |
| S928WVLU6EZIF | 3+ | 3+ | 14 | 12 | 85.7% | United States S928W: enough samples but no entry; not creating one for now |
| S928U1UEU6EZJD | 2 | 2 | 16 | 7 | 43.8% | Below the install threshold |
| S921BXXSIEZJ1 / S921BXXUHEZIF | 3 / 4 | **0 / 0** | 15 / 12 | 0 | 0% | Exynos: 98260 does not apply to this platform either |

## 43499 engine (rtmutex)

| Build number | Distinct installs | Successful installs | Runs | Successes | Whole-round success rate | Verdict |
|---|---|---|---|---|---|---|
| S928BXXU6EZIF | 100 | **48** | 301 | 119 | 39.5% | Tested (S928B EZIF baseline) |
| S9280ZCS6DZH3 | 56 | **33** | 153 | 64 | 41.8% | Tested (DZF2 covers DZE2–DZH3) |
| S9280ZCS6DZI1 | 136 | **48** | 423 | 96 | 22.7% | No DZI1 entry, and it needs a separate payload (r37); not converted |
| S9280ZHU6EZIF | 41 | **20** | 122 | 51 | 41.8% | Covered by DZF2 |
| S9280ZCS6DZG1 | 26 | **13** | 115 | 33 | 28.7% | Covered by DZF2 |
| **F9560ZCS4DZH5** | 15 | **10** | 143 | 60 | 42.0% | **New entry this round** (Hong Kong Fold6, shares the DZF2 payload) |
| **S928U1UEU6EZIF** | 13 | **7** | 34 | 18 | 52.9% | United States S928U1: succeeds with the S928B EZIF payload; entry still to be evaluated (no Region for United States) |
| **F956NKSU4EZIH** | 9 | **6** | 33 | 21 | 63.6% | **New entry this round** (Korea Fold6, shares the S928B EZIF payload) |
| S9210ZCS6DZI1 | 25 | 11 | 135 | 15 | 11.1% | Tested (S9210 DZI1 entry) |
| S9210ZCS6DZH3 | 5 | **5** | 24 | 17 | 70.8% | Covered by DZF2 (DZH3 is in range) |
| S9280ZCS6DZF2 | 7 | 4 | 11 | 7 | 63.6% | DZF2 baseline |
| **W9025ZCS4DZH5** | 3 | **3** | 39 | 29 | 74.4% | **New entry this round** (W25 DZH5) |
| **W9025ZCS4DZG3** | 4 | **4** | 4 | 4 | 100% | **This entry converted to tested** |
| S9280ZCS6DZE2 / S9280ZHS6DZG1 | — | ≤1 | — | — | Low | Not converted |
| CZB2 (S9210/S9280ZCS5CZB2) | 3 | 2 | 7 | 2 | 28.6% | Stays untested |
| S9260ZHU6EZIF | 9 | 5 | 134 | 5 | 3.7% | Counter-example: lucky hit, not converted |
| S928BXXS6EZJ1 | 42 | 2 | 110 | 4 | 3.6% | 43499 is already fixed on EZJ1 and should no longer be used (hence the new 98260 entry) |

## Actual changes this round

| Change | Basis |
|---|---|
| Added `S928BEZJ1` (98260 + 3.2.5) | 22 distinct successful installs; prevents EZJ1 users from mistakenly using 43499's EZIF entry (3.6%) |
| Added `S9280EZJ1` (98260 + 3.2.5) | 4 distinct successful installs |
| Added `F9560DZH5` (43499, shares the DZF2 payload) | 10 distinct successful installs + two manual successes in issue #36 |
| Added `F956NEZIH` (43499, shares the S928B EZIF payload) | 6 distinct successful installs |
| Added `W9025DZH5` (43499, shares the DZF2 payload) | 3 distinct successful installs |
| `W9025DZG3` converted to `tested = true` | 4 distinct installs, all successful |
| Not converted: `S9280DZJ3` | Only manual staging verification; no run logs in the app yet |

## Notes and limitations

- `build_tag` in the logs comes from the device fingerprint; the build strings of a few third-party ROMs / non-Samsung devices are garbage values and have been filtered by Samsung build format.
- A success on a build may come from "the user manually picked a different profile". This table counts that as "the build works",
  since it proves the payload runs on that kernel; but the entry point should still be provided by the matching entry, so users do not mistakenly pick a GHOSTLOCK entry.
- Whole-round success rates are naturally low (GhostLock runs many attempts per round, and 98260 parked failures need a reboot),
  so the thresholds differ by engine rather than one blanket 60%.
