# RootMyS24 documentation hub

> This directory holds all project documentation, grouped by purpose. The root [README](../README.md) is the
> entry point; this page is the complete index.
> Target-firmware calibration reports and the research methodology are mirrored in the research repository
> [samsung-root-research](https://github.com/NanoTurtle1145/samsung-root-research) (the research repository is
> authoritative).

---

## Grouped index

### 1. Getting started

| Document | Contents |
|---|---|
| [Root README](../README.md) | project overview, quick start, supported devices, project layout, how to build |
| [Contributing](../CONTRIBUTING.md) | what a report must include, adaptation flows for both engines, hard PR requirements, licensing notes |
| [Authorization plan](auth-plan.md) | Shizuku / wireless-debugging direct connection / pairing code / notification pairing, status of each option |
| [Privacy policy](PRIVACY.md) | how run logs are uploaded, how device identifiers and IP addresses are handled |
| [BakaSU kernel mode](bakasu-kernel-mode.md) | experimental switch: use Samsung's adapted BakaSU LKM instead of KernelSU |

### 2. Release notes

| Version | Date | Highlights |
|---|---|---|
| [v3.8.0-beta.1](release-v3.8.0-beta.1.md) | 2026-12-05 | reverted the incorrect alpha.4 block |
| [v3.8.0-alpha.3](release-v3.8.0-alpha.3.md) | 2026-12-05 | EZK1 recalibrated |
| [v3.8.0-alpha.2](release-v3.8.0-alpha.2.md) | 2026-12-05 | F9560 DZJ1 support |
| [v3.8.0-alpha.1](release-v3.8.0-alpha.1.md) | 2026-12-01 | engine rename + 98260 guidance; W9025/UFEZJ6; EZK1 correction |
| [v3.7.2](release-v3.7.2.md) | 2026-11-28 | DZJ3 verified and moved into the official s24 package; extended to SM-S9210 (e1q) |
| [v3.7.1](release-v3.7.1.md) | 2026-11-28 | **fix**: payload entry manifest/asset packaging (restored 9 entries including DZJ3 and S24 FE to all/exp; restored verified entries to s24/fold/w) |
| [v3.7.0](release-v3.7.0.md) | 2026-11-28 | **stable**: KernelSU 3.3.1 KDP, S24 FE calibration (experimental), kernel-build safety gate (EZK1), model/settings/log page rework, M3 Expressive motion |
| [v3.7.0-alpha.1](release-v3.7.0-alpha.1.md) | 2026-11-20 | **alpha**: KernelSU 3.3.1 KDP driver (incl. One UI 9), automatic model detection / coverage by kernel build number, settings split across two pages, log history on a separate page with the ID generated when a run starts |
| [v3.6.4-beta.1](release-v3.6.4-beta.1.md) | 2026-11-14 | pre-release: per-target payloads (first being DZJ3), #35 module disabling changed to a `disable` marker |
| [v3.6.3](release-v3.6.3.md) | 2026-11-10 | on-device run-log archiving + log IDs, local log history |
| [v3.6.2](release-v3.6.2.md) | 2026-11-08 | safe unlink (a soft reboot no longer becomes a hard reboot), one attempt per boot enforced |
| [v3.6.0](release-v3.6.0.md) | 2026-11-07 | new 98260 UAF engine (dual-engine switching) |
| [v3.5.6](release-v3.5.6.md) | 2026-11-07 | UI fixes (privacy card / Markdown / installation ID) |
| [v3.5.5](release-v3.5.5.md) | 2026-11 | EZIF support and KSU version selection |
| [v3.5.2](release-v3.5.2.md) | 2026-10 | full support for the European S24 Ultra line, EZIF verified, three new-generation payloads awaiting verification |
| [v3.5.1](release-v3.5.1.md) | 2026-10 | Korean Z Flip6 support, BakaSU experimental mode |
| [v3.5.0](release-v3.5.0.md) | 2026-10 | KernelSU 3.3.0 adaptation finished |
| [v3.4.0](release-v3.4.0.md) | 2026-09 | historic release |
| [v2.5.6](release-v2.5.6.md) / [v2.5.5](release-v2.5.5.md) / [v2.2](release-v2.2.md) | 2026-09 | region grouping, wireless-debugging consolidation, list-style firmware selection |

### 3. Design guidelines

| Document | Contents |
|---|---|
| [UI-GUIDELINES.md](UI-GUIDELINES.md) | **read before changing the UI**: corner-radius scale (8/12/20/28/32), row-card index/count rules, spacing scale, standard components, 7 common mistakes, change checklist |

### 4. How it works

| Document | Contents |
|---|---|
| [technical-principles.md](technical-principles.md) | how this app works: root cause of the vulnerability, the full exploitation chain, why no unlock is needed, risk notes, source cross-references |
| [research repo VULNERABILITY_ANALYSIS.md](https://github.com/NanoTurtle1145/samsung-root-research/blob/main/VULNERABILITY_ANALYSIS.md) | complete vulnerability analysis (authoritative): the cause of the rtmutex UAF, protection bypasses, the worklist race |

### 5. Firmware adaptation and calibration

**Methodology**

| Document | Contents |
|---|---|
| [adaptation-guide-full.md](adaptation-guide-full.md) | full adaptation guide (step by step, just follow it; includes decision criteria and failure classification) ⭐ |
| [adaptation-guide.md](adaptation-guide.md) | adaptation methodology (older version, a complete DZF2 retrospective, more about the theory) |

**Calibration reports (by engine)**

| Engine | Target | Platform / firmware | Kernel | Document |
|---|---|---|---|---|
| 98260 | SM-S9280 China DZJ3 | e3q-S9280ZCS6DZJ3 | 6.1.145 | [port-98260-S9280ZCS6DZJ3.md](port-98260-S9280ZCS6DZJ3.md) |
| 98260 | SM-S721B Europe S24 FE (**pending verification**) | r12s-S721BXXUEEZIF | 6.1.162 | [port-98260-S721BXXUEEZIF.md](port-98260-S721BXXUEEZIF.md) |
| — | **kernel build number is not reliable**: EZIF/EZJ1/EZK1 share a number but not a kernel | — | — | [known-kernel-builds.md](known-kernel-builds.md) |
| 98260 | SM-S9280/928B Hong Kong · Europe EZIF | e3q-S9280ZHU6EZIF / S928BXXU6EZIF | 6.1.162 | [s928b-ezif-target-complete.md](s928b-ezif-target-complete.md) |
| 43499 | China DZF2 (baseline, verified) | e3q-S9280ZCS6DZF2 | 6.1.145 | [adaptation-guide.md](adaptation-guide.md) |
| 43499 | Hong Kong DZE2 (verified) | e3q-S9280ZHS6DZE2 | 6.1.145 | [dze2-target-complete.md](dze2-target-complete.md) |
| 43499 | US S926U1 DZE2 (pending verification) | e2q-S926USQS6DZE2 | 6.1.145 | [dze2-xaa-target-complete.md](dze2-xaa-target-complete.md) |
| 43499 | Korea F741N DZE1 (verified) | b6q-F741NKSS4DZE1 | 6.1.145 | [f741n-dze1-target-complete.md](f741n-dze1-target-complete.md) |
| 43499 | China DZG1 (merged into DZF2) | e3q-S9280ZCS6DZG1 | 6.1.145 | [dzg1-target-complete.md](dzg1-target-complete.md) |
| 43499 | Hong Kong CZA1 | e3q-S9280ZHS4CZA1 | 6.1.128 | [cza1-target-complete.md](cza1-target-complete.md) |
| 43499 | S9210 China DZI1 | e1q-S9210ZCS6DZI1 | 6.1.145 | [port-e1q-S9210ZCS6DZI1.md](port-e1q-S9210ZCS6DZI1.md) |
| 43499 | China BYH7 (One UI 7, pending verification) | e1q-S9210ZCU4BYH7 | 6.1.99 | [oneui7-adaptation-report.md](oneui7-adaptation-report.md) → [byh7-target-complete.md](byh7-target-complete.md) |
| 43499 | S928B Europe AXK5/BYD9/CZA1 | e3q-S928BXXU4* | 6.1.75–6.1.128 | [s928b-eur-axk5-byd9-cza1-target-complete.md](s928b-eur-axk5-byd9-cza1-target-complete.md) |

### 6. Run logs and troubleshooting

| Document | Contents |
|---|---|
| [run-log-analysis.md](run-log-analysis.md) | line-by-line comparison of a DZF2 success against a BYH7 failure; table for reading failure signatures (cache gate / vmemmap / struct page offsets) |
| [run-log-success-analysis.md](run-log-success-analysis.md) | success-rate compilation from cloud logs: independent installs counted per build number + engine, and the rule for declaring something "verified" |
| [sm-s9380-rmg-root-experience.md](sm-s9380-rmg-root-experience.md) | SM-S9380 field experience: boot quiet-window timing, four struct page offsets, Shell/App domain differences |

> When reporting a problem please include the **run log ID** (app → run log → "copy ID", since v3.6.3).

### 7. Building and releasing

| Document | Contents |
|---|---|
| [ci-release.md](ci-release.md) | GitHub Actions signed builds and the release flow, required secrets |
| [separate-builds.md](separate-builds.md) | per-series APK builds (all / s24 / fold / exp) and what each channel means |

### 8. Experiments and planning

| Document | Contents |
|---|---|
| [bakasu-kernel-mode.md](bakasu-kernel-mode.md) | BakaSU experimental kernel mode (Samsung KDP/RKP/DEFEX) |
| [dirtyfrag-engine-plan.md](dirtyfrag-engine-plan.md) | DirtyFrag engine plan (alpha, not adopted) |
| [dzg1-resukisu-plan.md](dzg1-resukisu-plan.md) | DZG1 ReSukiSU / BakaSU roadmap |

### 9. Community solution evaluation

| Document | Contents |
|---|---|
| [community-kdp-ksu-331.md](community-kdp-ksu-331.md) | the KernelSU 3.3.1 KDP experimental build for DZJ3: what it solves, SHA-256 verification of the artifact, how it was built, limitations, three ways to bring it into this project |

### 10. Research material

| Document | Contents |
|---|---|
| [research-index.md](research-index.md) | complete index of research material (firmware / kernels / exploit projects / reference research / toolchain / releases) |
| [blog-s9280-root.md](blog-s9280-root.md) | blog post: bootloader-free root on the S24 Ultra China model in practice |
| [forum-and-admin.md](forum-and-admin.md) | forum and admin-panel documentation |

---

## Documentation maintenance conventions

1. **Release notes**: one `release-vX.Y.Z.md` per release; a pre-release is written into the same file (e.g.
   `release-v3.6.4-beta.1.md`).
2. **Calibration reports**: for 43499 use `<target>-target-complete.md`; for 98260 use
   `port-98260-<TAG>.md`, corresponding to `app/src/main/assets/samtimer/targets/<TAG>/`.
3. **Log archiving**: raw run logs go to the research repository under `07_发布物/run_logs/` and
   `devices_ports/` (they are not published with the app repository).
4. **Index sync**: after adding, deleting or renaming a `.md` under `docs/`, update this page and section 9
   ("Documentation") of the root README at the same time.
5. **Mirroring**: the research methodology and calibration reports are mirrored to
   [samsung-root-research](https://github.com/NanoTurtle1145/samsung-root-research); where they conflict the
   research repository is authoritative.
