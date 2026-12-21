# UI review: measured against Material 3 Expressive (with emphasis on color generation and motion)

> **Review target**: RootMyS9280 (released as RootMyS24) `main` @ `e50fab7` (by the time of finalization HEAD had moved to `59bb9f7`; that commit only touched the 98260 payload and `docs/port-98260-*`, with no UI code changes, so line numbers are unaffected)
> **Facts relied upon**: `material3 1.5.0-alpha25` (explicitly pinned above the BOM), `compose-bom 2026.06.01` (measured to be Compose 1.12.0-beta01), `navigation3-ui 1.1.5`, Kotlin 2.4.10, AGP 9.3.1
> **Method**: file-by-file source review → API and token values looked up in dependency AARs → numerical re-computation with a self-built LCh generator → cross-check against official specs/source.
> **Nature**: read-only review, no code was changed; path abbreviations in this document: `ui/` = `manager-ui/src/main/kotlin/cn/nanoturtle/rootmys9280/ui/`, `app/` = `app/src/main/kotlin/cn/nanoturtle/rootmys9280/manager/`.

---

## 1. Summary of conclusions

**This project's M3 foundation is better than most comparable apps**: the theme uses `MaterialExpressiveTheme` + `MotionScheme.expressive()` (`app/ui/theme/Theme.kt:59-66`), the color scheme covers 36/48 roles with a tone table that matches M3 item by item, the self-built LCh generator correctly performs gamut binary search, the AMOLED overlay is applied in the right place, and the floating-ball navigation is already driven by motion tokens without triggering recomposition.

**But "Expressive" is currently only fed to M3's own components; the project's own UI sits almost entirely outside the system.** Specifically, there are three gaps:

1. **Color generation**: the algorithm has three disprovable deviations (`error` uses the wrong color space, 12 fixed roles are missing, the primary chroma has no upper bound), plus a missing contrast chain (no contrast level, text diluted with alpha, `outline` used as a text color), and three user-visible defects (system bar icons follow the system rather than the app theme, the announcement cards become 4 near-white cards in dark mode, and **in floating navigation mode the bottom-anchored button is covered by the three-button navigation bar**).
2. **Motion**: of the 37 motion points across the repo, only one — `FloatingPanelNav` — reads the motion scheme; page transitions use Navigation3's default **700 ms pure crossfade** (2–4× slower than Expressive's 150–500 ms, and with no sense of direction); 0 list insert/remove animations use `animateItem`; and `Ambience`'s hand-written frame loop ignores the system "remove animations" setting.
3. **Shape**: M3 Expressive's most signature features — shape morph / the 35-shape library / new components (ButtonGroup, SplitButton, FloatingToolbar, wavy progress, LoadingIndicator) — are **all available** in this version's dependencies, yet none is used.

**The 6 things recommended first** (≈ 30 lines of change in total, very low risk, immediately visible benefit):

| # | Item | Location |
|---|---|---|
| 1 | Pass `transitionSpec`/`popTransitionSpec` to `NavDisplay`, 700 ms → 150/450 ms expressive + direction | `app/ui/VectorApp.kt:104` |
| 2 | Make `AmbientSurface` respect the system animation scale (read `coroutineContext[MotionDurationScale]`) | `ui/ambience/AmbientSurface.kt:56` |
| 3 | Status header: color via the effects spec, shape via the spatial spec, drop `tween(420)` | `ui/StatusHeader.kt:121,282` |
| 4 | Add `Modifier.animateItem()` to keyed lists | `ui/logs/LogsScreen.kt:510` etc. |
| 5 | Remove `copy(alpha=…)` from secondary text, `outline` as a text color, and hard-coded announcement card colors | see §4 C2/C3 |
| 6 | Fill in the 12 fixed roles + fix the `error` hue | `ui/theme/SeedScheme.kt` |
| 7 | Add `navigationBarsPadding()` to `NavDisplay` in floating navigation mode (this is a bug fix, see C17) | `app/ui/VectorApp.kt:104` |

---

## 2. The yardstick: what M3 Expressive actually says about "color generation" and "motion"

### 2.1 Color generation

**Role system**: M3 has 26 standard color roles, plus **add-on roles**: the 5 `surfaceContainer*`, `surfaceDim`/`surfaceBright`, and 12 fixed roles (`primaryFixed`/`primaryFixedDim`/`onPrimaryFixed`/`onPrimaryFixedVariant` × primary/secondary/tertiary).

- The official definition of fixed roles is "fill colors that **keep the same tone in both light and dark themes**, for brand blocks that must stay unchanged when the theme switches"; the official docs also **explicitly warn** that they do not follow the theme and carry contrast risk ([Color roles](https://m3.material.io/styles/color/roles)).
- The five `surfaceContainer` levels are "container colors named by emphasis level"; since 2023-02 the official guidance has **replaced +1~+5 elevation blending with tone-based roles**; Compose components have defaulted to `surfaceContainer*` since 1.3.0-alpha02 ([Color system](https://m3.material.io/styles/color/system), [release notes](https://developer.android.com/jetpack/androidx/releases/compose-material3)).
- The official tone table (MCU `color_spec_2021`, [source](https://github.com/material-foundation/material-color-utilities/blob/main/typescript/dynamiccolor/color_spec_2021.ts)) is not just 0/10/…/100: neutral needs the fine steps `4, 6, 12, 17, 22, 24, 87, 92, 94, 95, 96, 98` to serve surface levels; and **tone is a function of contrast level** (`ContrastCurve`).

**Contrast**: officially there are only **three levels** (Standard / Medium / High, semantically the default, ≥3:1 and ≥7:1), and MCU's internal scale is `-1 … +1` (four anchors -1 / 0 / 0.5 / 1). **Compose still has no contrastLevel entry point**: full-library searches of the `1.5.0-alpha25` and `1.6.0-alpha01` AARs return 0 hits for `contrastLevel`, only `dynamicLightColorScheme(Context)` / `dynamicDarkColorScheme(Context)` / `dynamicTonalPalette(Context)`. Getting the three contrast levels requires wiring up [material-color-utilities](https://github.com/material-foundation/material-color-utilities) yourself.

**Dynamic color**: the source of system dynamic color is the wallpaper; a system process does the quantization/scoring and the app only consumes it; Android's system default variant is **TonalSpot** (primary C=36). MCU has 9 scheme variants: `Content / Expressive / Fidelity / FruitSalad / Monochrome / Neutral / Rainbow / TonalSpot / Vibrant`; `SchemeExpressive` is officially described as "**intentionally departing from the source color**", with primary hue **+240°** and C=40 under the 2021 spec, while the 2025 spec keeps the source hue but pushes chroma to 48/36 — i.e. **Expressive looks "more vivid"**, and `dynamicLightColorScheme()` cannot deliver that vividness.

**HCT vs CIE LCh**: their **tone is identical** (both are L\*), but hue/chroma are CAM16 and CIELAB quantities respectively and **are not interchangeable**. This directly causes a real bug in this project (see §4 C5).

### 2.2 Motion

**The core change in M3 Expressive is "replacing duration+curve with springs"**. Official wording: "In the expressive update, components and motion now use the motion physics system, which uses springs… The easing and duration system … is no longer maintained" ([Easing and duration](https://m3.material.io/styles/motion/easing-and-duration)).

`MotionScheme` has 6 specs, with spatial (position/size/corner radius/rotation) and effects (color/opacity) separated. The official website gives only curves, not parameters, for the values; the table below is cross-checked against both the AOSP token source and the local AAR ([ExpressiveMotionTokens.kt](https://github.com/androidx/androidx/blob/androidx-main/compose/material3/material3/src/commonMain/kotlin/androidx/compose/material3/tokens/ExpressiveMotionTokens.kt), consistent with the classes.jar of `material3-android-1.5.0-alpha25`):

| scheme | spec | damping | stiffness | official Web equivalent curve | nominal duration |
|---|---|---|---|---|---|
| expressive | default spatial | 0.8 | 380 | `0.38,1.21,0.22,1.00` | 500 ms |
| expressive | fast spatial | 0.6 | 800 | `0.42,1.67,0.21,0.90` | 350 ms |
| expressive | slow spatial | 0.8 | 200 | `0.39,1.29,0.35,0.98` | 650 ms |
| expressive | default effects | 1.0 | 1600 | `0.34,0.80,0.34,1.00` | 200 ms |
| expressive | fast effects | 1.0 | 3800 | `0.31,0.94,0.34,1.00` | 150 ms |
| expressive | slow effects | 1.0 | 800 | `0.34,0.88,0.34,1.00` | 300 ms |
| standard | default spatial | 0.9 | 700 | `0.27,1.06,0.18,1.00` | 500 ms |
| standard | fast spatial | 0.9 | 1400 | same as above | 350 ms |
| standard | slow spatial | 0.9 | 300 | same as above | 750 ms |
| standard | effects ×3 | 1.0 | 1600 / 3800 / 800 | same as expressive | 200 / 150 / 300 ms |

> An easy pitfall: `spring(dampingRatio = Spring.DampingRatioMediumBouncy)` **only changes the damping, not the stiffness** — it keeps the default stiffness=1500 and reads as jitter, "fast and bouncy". Expressive's "bounce" is `0.6 / 800`: higher damping, lower stiffness.

**Legacy duration tokens** (still used for page transitions): short1-4 = 50/100/150/200, medium1-4 = 250/300/350/400, long1-4 = 450/500/550/600, extraLong1-4 = 700/800/900/1000 ms.
**Easing**: Emphasized `(0.2,0,0,1)` (in Compose it is the same as Standard; the official Android version is two-segment), Emphasized decelerate `(0.05,0.7,0.1,1)`, Emphasized accelerate `(0.3,0,0.8,0.15)`.

**The six official transition patterns (current naming; older names are no longer used)**: Container transform / Forward and backward / Lateral / Top level / Enter and exit / Skeleton loaders. "shared axis" and "fade through" no longer appear as pattern names in the current docs ([Transitions](https://m3.material.io/styles/motion/transitions)).

**Expressive components and shape library**: 35 `MaterialShapes` (`Cookie9Sided`, `Clover4Leaf`, `Burst`, `Arch`…) + `Morph` + shape-morph animation via `toShape()`; 14 new/updated components including Button groups, FAB menu, Loading indicator, Split button, Toolbars ([official blog](https://m3.material.io/blog/building-with-m3-expressive)).

**Accessibility**: Compose already wires the system `ANIMATOR_DURATION_SCALE` into `MotionDurationScale` (public interface `androidx.compose.ui.MotionDurationScale`, with `WindowRecomposer` continuously collecting the system setting), so all animations going through `AnimationSpec` comply automatically; but **hand-written frame loops are unaffected**. Note also: `LocalMotionDurationScale` **is not a public API** (a full-library search of compose-ui 1.12.0-beta01 returns 0 hits); to read the scale, use `coroutineContext[MotionDurationScale]?.scaleFactor` inside a coroutine.

---

## 3. Current state assessment

### 3.1 Already good, no need to revisit (avoid duplicate work)

1. **`MaterialExpressiveTheme` + `MotionScheme.expressive()`** (`app/ui/theme/Theme.kt:59-66`) —— in-library component animations (BottomSheet, TabRow, FAB, Switch, NavigationSuiteScaffold) comply automatically.
2. **All 36/48 roles explicitly covered, tone table matching M3 item by item** (`ui/theme/SeedScheme.kt:80-157`): `surfaceContainerLowest/Low/Container/High/Highest` = 100/96/94/92/90 (light) and 4/10/12/17/22 (dark), `surfaceBright/Dim`, `inverseSurface/OnSurface`, `inversePrimary`, `outline`/`outlineVariant`, `surfaceTint`, `scrim` are all correct.
3. **Correct gamut handling**: preserve tone and hue, binary-search for the maximum in-gamut chroma instead of clipping RGB channels (`ui/theme/SeedScheme.kt:221-249`).
4. **Contrast independent of the seed**: measured for the main pairings ≥4.5:1 (with the default seed, primary/onPrimary is 6.46 light and 7.72 dark; surface/onSurface is 16.3/14.3).
5. **AMOLED overlay applied in the right place**: the surface roles are `copy`d after the dynamic/seed scheme, so the wallpaper accent colors are fully preserved (`ui/theme/AmoledScheme.kt:17-27`).
6. **The color wheel works in LCh space rather than HSV**, and the 320k-pixel rendering runs on `Dispatchers.Default` with caching by tone (`ui/ColorWheel.kt:42-68`).
7. **Floating-ball navigation really uses motion tokens**, and reads the animation values in `absoluteOffset` / `graphicsLayer`, so dragging does not trigger recomposition (`ui/navigation/FloatingPanelNav.kt:146-156`, `:381`).
8. **Semantic log level colors** (`error/tertiary/primary/outlineVariant` + letter/shape redundancy, `ui/logs/LogRows.kt:462-479`), and **full-chain theming of WebView/HTML** (CSS generated from ColorScheme + `color-scheme` + forced uiMode, `ui/store/StoreHtml.kt:172-245`).
9. **Haptic levels in place** (20 sites: LongPress opens the arc, SegmentTick scrubs the color wheel, Confirm selects…).
10. **The design intent of the status header's triple encoding of "shape + motion + color"** (`ui/StatusHeader.kt:69-72` comment) is entirely correct — only the implementation has not caught up (see §5 M5/M11).

### 3.2 Color generation chain

```
SettingsRepository(dynamic_color 默认 true, seed_color, amoled_black)
        │
        ├─ dynamic && API≥31 ─→ dynamicDark/LightColorScheme(context)   ← 系统壁纸（TonalSpot）
        └─ 否则 ─────────────→ SeedScheme.of(seed, dark)                ← 自建 LCh ramp
        │
        └─ dark && amoled ─→ toAmoled() 压黑表面
        │
        └─ MaterialExpressiveTheme(colorScheme, PixelShapes, MotionScheme.expressive())
```

The structure is correct; the problems are all in the details: the dynamic branch is **not cached**, the seed branch lacks the fixed roles, the two paths get fixed roles from different sources, there are no contrast levels, and there is no transition when switching.

### 3.3 Current state of motion (quantified)

- 37 motion points across the repo (including the two copies under `app/` and `manager-ui/`); **only 2 files, 4 lines in total, read `MaterialTheme.motionScheme`**.
- Hard-coded timings: `tween(420)` (status header color + corner radius), `tween(1900)` (breathing), `tween(1600)` (loading spinner), `tween(320)/tween(180)` (language switch), `tween(320)` (splash), `spring(MediumBouncy)` (language checkmark).
- Page transitions: `NavDisplay` receives no spec → **defaults to `fadeIn(tween(700)) togetherWith fadeOut(tween(700))`** (nav3 `NavDisplay.android.kt:32-39`), with no translation, no direction and no shared elements.
- `animateItem` / `animateContentSize` / `SharedTransitionLayout` / `sharedElement` / `LookaheadScope`: **0 occurrences**.

---

## 4. Color generation improvements

### C1 (P0) System bar icon lightness follows the "system", not the app theme

- **Symptom**: all four activities call the no-argument `enableEdgeToEdge()` (`app/ui/MainActivity.kt:36`, `app/ui/screens/logs/RunLogHistoryActivity.kt:57`, `app/ui/firmware/FirmwareSelectActivity.kt:78`, debug `DemoActivity.kt:81`). The no-argument version's `detectDarkMode` reads the **system** night mode and only re-runs when the configuration changes; switching `ThemeMode` inside the app is pure Compose state and does not trigger a configuration change.
- **Consequence**: system dark + app set to Light → white icons on a light background are nearly invisible; system light + app set to Dark/AMOLED → black icons on a dark background. This is a hard defect that reproduces by simply toggling the theme in settings.
- **Fix**: set it in `VectorTheme` according to the resolved `dark` (about 10 lines):

```kotlin
val view = LocalView.current
val window = (view.context as? Activity)?.window
LaunchedEffect(dark) {
    window ?: return@LaunchedEffect
    WindowCompat.getInsetsController(window, view).apply {
        isAppearanceLightStatusBars = !dark
        isAppearanceLightNavigationBars = !dark
    }
}
```

### C2 (P0) Text diluted with alpha drops below 4.5:1 in light mode

- **Symptom and measurements** (default seed, recomputed via sRGB relative luminance):

| Location | Code | Light-mode contrast |
|---|---|---|
| `ui/ApiBadge.kt:31` | `onSurfaceVariant.copy(alpha = 0.7f)` (8sp) | **3.97:1** ❌ |
| `ui/logs/StackTrace.kt:175` | `onSurfaceVariant.copy(alpha = 0.7f)` (11sp) | **3.97:1** ❌ |
| `ui/StatusHeader.kt:201` | `onContainer.copy(alpha = 0.62f)` (24sp brand text, over the dynamic gradient + ambience) | 4.39 / **3.13:1** (Neutral) ⚠️ |
| `ui/logs/LogRows.kt:204,418` | timestamps use `outline` (in M3's definition outline is a **border** role) | 4.27 / **3.85:1** ❌ |

- **Against M3**: `onSurfaceVariant` is itself the role for "de-emphasized but still ≥4.5:1", so multiplying it by alpha de-emphasizes it twice; hierarchy should be expressed with roles (`onSurface` → `onSurfaceVariant` → border color), and alpha is only acceptable where color carries no usability information.
- **Fix**: drop the 0.7 alpha; change `muted` to `onSurfaceVariant`; change the brand text to 0.75 with an opaque backdrop (or make it fully opaque and rely on font size for differentiation). Also add "text colors must not use alpha" to `docs/UI-GUIDELINES.md` §3.

### C3 (P0) Two hard-coded colors break in dark/AMOLED

- **Announcement card** (`app/ui/components/AnnouncerCard.kt:147-171`): the four levels hard-code light-mode color pairs (`#FFF3E0/#8A4B00`, `#FFEBEE/#9B1C1C`, `#E8F0FE/#1B3A6B`, `#F1F3F6/#33383D`). In dark mode these become 4 near-white cards on a black background (about 16:1 against surface). Change it to `@Composable fun styleOf(level)` mapping to `primaryContainer / tertiaryContainer / errorContainer / surfaceContainerHigh` — other places in the repo (`LogRows`, `StatusHeader`) already do it this way.
- **RootFlow success badge** (`app/ui/screens/rootflow/RootFlowScreen.kt:477-480`): `Color(0xFF4CAF50).copy(alpha=0.15f)` background + `#2E7D32` text measures **2.90:1** in dark and 4.27:1 in light, both failing. Change to `primaryContainer`/`onPrimaryContainer` (13.3/7.2).

### C4 (P1) 12 fixed roles missing: the seed path is forever baseline purple

- **Symptom**: `SeedScheme` only fills 36 roles, omitting `primaryFixed / primaryFixedDim / onPrimaryFixed / onPrimaryFixedVariant` × primary/secondary/tertiary. The parameters not passed fall back to the `lightColorScheme()/darkColorScheme()` defaults = **M3 baseline purple** (`primaryFixed = #EADDFF`, `primaryFixedDim = #D0BCFF`, `secondaryFixed = #E8DEF8`, `tertiaryFixed = #FFD8E4`).
- **Additional inconsistency**: the dynamic path **does** fill them (`DynamicTonalPalette.android.kt` reads from `system_primary_fixed`), so "dynamic color on = fixed follows the wallpaper, dynamic color off = fixed is always purple".
- **Current risk**: in-library components do not yet consume fixed (a search of the alpha25 AAR finds only declarations), so nobody sees it yet — but any new code writing `colorScheme.primaryFixed` exposes it immediately; Expressive's "vibrant color / brand blocks" actively encourage using it.
- **Fix** (add 12 parameters to each of the two branches, with tone mappings matching the official tokens):

```kotlin
primaryFixed = primary[90],  primaryFixedDim = primary[80],
onPrimaryFixed = primary[10], onPrimaryFixedVariant = primary[30],
// secondary/tertiary 同理（light 与 dark 取值相同——fixed 按定义不随主题变）
```

### C5 (P1) `error` uses the wrong color space: the red leans magenta

- **Symptom**: `val error = Ramp(25f, 84f)` (`ui/theme/SeedScheme.kt:76-78`). 25 is **CAM16/HCT's hue**, and stuffing it directly into CIE LCh produces `#BF0031` (numerical recomputation agrees).
- **Against the official value**: M3 error tone40 = `#B3261E`, whose **CIE Lab hue = 36.4** and C=68.2 (recomputed). The project's current hue is off by **≈11°**, which is visible to the naked eye (red-orange vs magenta).
- **Fix**: `Ramp(36.4f, 68f)`, or hard-code the six official values (`#B3261E / #8C1D18 / #F9DEDC / #410E0B …`). This is also a ready-made example of "HCT's hue cannot be filled into Lab directly" and deserves a code comment.

### C6 (P1) Primary chroma has a lower bound but no upper bound: vivid seeds are inconsistent between light and dark

- **Symptom**: `chroma.coerceAtLeast(48f)` (`ui/theme/SeedScheme.kt:71`). When the seed is very vivid, the seed chroma is used directly: the violet preset `#7C4DFF` (C=101.7) → light primary `#6238E7` (neon purple), while tone 80 is compressed by the gamut to C=37.8 → `#D5BAFF` (lavender). Toggling light/dark in the same theme halves the vividness. Same for the blue preset (82.8 → 33.5).
- **Against M3**: the whole point of HCT's constant chroma is to keep the two ends perceptually consistent (TonalSpot 36; Expressive 2025 spec 48/36).
- **Fix**: `coerceIn(48f, 72f)` to stop the bleeding first; if you want "Expressive vividness", switch to MCU's `SchemeExpressive` per C15 and let it clamp itself.

### C7 (P1) AMOLED misses 3 roles, and the container levels are indistinguishable

- `surfaceBright` is not overridden (still tone 24 ≈ `#323B3D`, a gray block on a pure black surface), `surfaceVariant` is not overridden (`#374A4E`; Markdown code blocks/quotes/table headers all use it, giving "light gray blocks on black" under AMOLED), and `outlineVariant` is only **1.82:1** against `#1C1C1C` (dividers essentially disappear).
- The five container levels `#000/0A/10/16/1C` have adjacent contrast of only **1.04–1.06:1**, and `surfaceContainer` is 1.10:1 against the background — which amounts to abandoning the whole "layer with container colors" language.
- **Fix**: ① add `surfaceBright = #1C1C1C`, `surfaceVariant = #1A1A1A`, and raise `outlineVariant` to `#2E2E2E` or above; ② give cards an `outlineVariant` border (M3 Expressive itself is moving toward expressing hierarchy with "shape + explicit borders"); ③ long term, change the 5 levels to equal L\* steps (tone 3/6/9/12/15) instead of equal sRGB gray steps. **Do not touch** the true black of `surface`/`background` — that is the point of AMOLED.

### C8 (P1) No contrast level, and the system high-contrast setting is not read

- There is no `contrastLevel` / `isHighTextContrastEnabled` / `LocalAccessibilityManager` anywhere in the repo. Officially there are three levels (Standard / Medium 3:1 / High 7:1).
- **Fix** (a minimal implementation without pulling in a library): add a third parameter to `SeedScheme.of(seed, dark, contrast)` and shift tones wholesale per level (e.g. for high contrast: `onSurfaceVariant 30→20`, `outline 50→40`, `onXContainer 10→5`, and lower `surfaceContainerHigh` by one step); on the reading side use `AccessibilityManager.isHighTextContrastEnabled()` on API 36+, and `Settings.Secure.getInt(cr, "high_text_contrast_enabled", 0)` on 27–35 (note that this constant is not a public field, so a literal is required). Put the UI entry in the color section of `AppearanceSheet`, next to the AMOLED switch.
- If you are willing to pull in `material-color-utilities`, just use `SchemeTonalSpot(hct, isDark, contrastLevel)` to skip all the derivation and solve C4/C5/C6/C15 at the same time.

### C9 (P2) No transition when switching theme/color

- `Theme.kt` has no animation at all, so the whole screen jumps the instant `ColorScheme` changes. Material You fades over ~300 ms when the wallpaper/color changes, and this project's own theme comment says "make changes feel caused" — yet here it is exactly "instantly reset".
- **Fix**: wrap `MaterialExpressiveTheme` in `Crossfade(targetState = scheme, animationSpec = tween(300))` (cheapest, visually acceptable); or apply `updateTransition` to only the 8 most-used roles. Note that during `Crossfade` two theme trees coexist, so pages with ambience run dual frame loops (combine with M12 to shorten/pause).

### C10 (P2) The dynamic scheme is not `remember`ed: it is rebuilt on every recomposition and invalidates the whole tree

- `app/ui/theme/Theme.kt:52-54` has no `remember` on the two dynamic branches, while the seed branch does (`:55`). `ColorScheme` does not override `equals` and `MaterialTheme` uses `staticCompositionLocalOf` → unequal values invalidate the entire subtree. Change to `remember(dark) { dynamicDarkColorScheme(context.applicationContext) }`.

### C11 (P2) The color wheel round-trips through tone60 ARGB, so the thumb springs back

- `AppearanceSheet.kt:265` converts the pointer position to `wheelColor(h, c).toArgb()` and stores it as the seed, then `:260` uses `Color(seed).toWheel()` to invert it. At the wheel's rim the color is out of gamut → chroma is clipped: a request of 110 in the cyan direction leaves only ~34, so on release the thumb jumps from 100% radius back to 31%.
- **Fix**: store the seed as two Floats (hue, chroma) (or a packed long), add an `of(hue, chroma, dark)` overload to `SeedScheme.of` that skips `toLch()`; update only the in-memory flow while dragging, and persist on `onDragEnd` (currently it does `prefs.edit().apply()` on every pointer move).

### C12 (P2) `TonalPreview` is misnamed

- In dynamic mode the preview shows 10 **mixed roles** (primary, onPrimaryContainer, primaryContainer…), not a tonal ramp; in seed mode it **hard-codes chroma to 48** (`AppearanceSheet.kt:338`), which disagrees with the real primary ramp (`max(seedC, 48)`) — the violet preset previews `#6A509E` vs the actual `#6238E7`.
- **Fix**: expose the real ramps (`SeedScheme.primaryRamp(seed)`), display the 5 ramps grouped by primary/secondary/tertiary/neutral, and label each swatch with its tone number.

### C13 (P2) API<31 + default `dynamicColor=true` → no color swatch is selected at all

- Dynamic color defaults to on (`SettingsRepository.kt:30`), but the dynamic dot is only shown on API≥31 (`AppearanceSheet.kt:194,206`); the preset selection condition is `!dynamicColor && …`. So on Android 11 and below, in the default state "no source is selected" and the user cannot tell where the theme comes from. Change to `val effectiveDynamic = dynamicColor && supportsDynamic` and base the selection on that.

### C14 (P2) The first frame may flash white/black

- `app/src/main/res/values/themes.xml` has no `windowBackground`, no `values-night/themes.xml`, and no `windowSplashScreenBackground`; the platform splash uses the system `?android:colorBackground`, and `setKeepOnScreenCondition { false }` makes it withdraw on the very first frame. So "App Dark + system Light" flashes white for one frame.
- **Fix**: add `android:windowBackground` to both `values/themes.xml` and `values-night/themes.xml` (light ≈ `#F0FBFE`, dark `#0B1517`, AMOLED may use `#000000`), and add `windowSplashScreenBackground` for API 31+.

### C15 (P2) There is no entry point for "pick a color from an image" or for "Expressive vividness"

- Today there are only "system wallpaper / 8 presets / color wheel". M3's image color pipeline is: quantization (`QuantizerCelebi`) → `Score` → generate the scheme; Android has no ready-made `ImageUtils`, so you must decode the Bitmap, take the pixels and feed MCU yourself. About 150 lines + a dependency, so P2.
- Another cheaper route to the "Expressive feel": **generate the seed scheme with MCU's `SchemeExpressive`** (2025 spec: primary C=48/36). That is both more vivid and more stable than the current "no upper bound" approach (and fixes C6 too). If you do not want to pull in a library, you can instead adjust `SeedScheme`'s chroma curve per tone (request less at low tone, more at high tone) to approximate the "constant chroma" look.

### C16 (P2) `docs/UI-GUIDELINES.md` is out of date

- §2.2/§5.7 still say "this repository's Material3 version cannot use `SegmentedButton`", but `AppearanceSheet.kt:40-43,165-182` is using it and compiles fine. That restriction disappeared after upgrading to 1.5.0-alpha25, so the docs need updating; otherwise later PRs will remove it following the old guideline.

### C17 (P0, reproduced on a real device) In floating navigation mode, bottom-anchored elements are covered by the system three-button navigation bar

- **Symptom** (SM-S9280 physical device, `navigation_mode=0` three-button navigation, `material3 1.5.0-alpha25`): after enabling floating navigation in settings, the "Soft reboot (load modules)" pill at the bottom of the log page sits over the system navigation bar area, and the three virtual keys `III 〇 ◁` are drawn directly on top of the button. Screenshot evidence: `/tmp/rms24_float.png` (captured in this session).
- **Root cause**: it is not that `FloatingPanelNav` ignores insets — it reads `WindowInsets.safeDrawing` and clamps the ball within `[safeDrawing, window]` (`ui/navigation/FloatingPanelNav.kt:164-197`, and the comment explains that "the scaffold does not consume insets in None mode, so we read them ourselves"). The real problem is that **the page content** takes care of the bottom inset for nobody:
  - Floating navigation uses `NavigationSuiteType.None`, for which `NavigationSuiteScaffold` does `consumeWindowInsets(NoWindowInsets)` and does not reserve height for the bottom system bar either (adaptive-navigation-suite `NavigationSuiteScaffold.kt:1523-1553`). Content therefore fills the whole window and bottom-anchored elements land behind the system navigation bar.
  - The log page's pill is directly `align(Alignment.BottomCenter).padding(bottom = 16.dp)` (`app/ui/screens/logs/LogsScreen.kt:186`) with no inset at all; in non-floating mode this scaffold reserved the height for it, which is why it never surfaced.
  - Same class of problem: the log-jump FAB row in `manager-ui`, `Modifier.align(Alignment.BottomEnd).padding(12.dp)` (`ui/logs/LogsScreen.kt:534`); **upstream Vector still has no inset at that same spot** (`JingMatrix/Vector` `manager-ui/.../logs/LogsScreen.kt:549`).
- **Upstream actually fixed the same class of problem**: `JingMatrix/Vector` PR **#885** / commit `1c1b829f` (2026-08-07, title *"Keep the bars docked to the window out of the navigation bar"*) used **the same remedy** (`navigationBarsPadding()`) on the Home feed's bottom row + the docked bars of three detail pages, and its commit message describes the root cause exactly as this section does:
  > "…the navigation container is hidden away from a panel root and NavigationSuiteScaffold consumes NoWindowInsets while hidden: nothing above the screen has taken the system bars. With three-button navigation that is 48dp…"
  Two reusable implementation details: ① for a docked bar, add the padding **inside the Surface** (otherwise the fill color breaks above the navigation bar and exposes a band of background color); ② Home sets `contentWindowInsets = 0` so the header can extend under the status bar, so the bottom must be taken back separately via `ScaffoldDefaults.contentWindowInsets.only(WindowInsetsSides.Bottom)`.
  Why this fork still has the bug: `manager-ui` was imported from Vector on August 17 (later than #885), and `RepoDetailsScreen` carries those two calls itself, but the Home/Scope/Troubleshoot/FrameworkUpdate fixes from #885 do not exist in this app; and this app's panels (RootFlow, Settings, Logs) **are not Scaffolds**, so no layer has ever taken the bottom inset — hence both the per-location fixes following the upstream principle and a shell-level fallback are needed.
- **Fix** (landed before this commit, see the git working tree):
  1. `app/ui/VectorApp.kt:104`: add `modifier = Modifier.navigationBarsPadding()` to `NavDisplay`. In navigation-bar/navigation-rail mode the scaffold has already consumed the bottom inset, so this padding is 0 and adding it unconditionally is safe; in floating mode (and navigation-rail mode) it fills in exactly the missing segment, **fixing bottom-anchored content on all pages at once**. The floating ball is its sibling node and still positions itself by `safeDrawing`, so it is unaffected.
  2. `app/ui/screens/logs/LogsScreen.kt:186` and `ui/logs/LogsScreen.kt:534`: add another `navigationBarsPadding()` to each. After the outer one is added, the inner ones read the already-consumed 0, so there is no doubling; the point is to make these two spots **independent of the shell implementation** and to make it easy to submit the manager-ui change to upstream Vector as-is.
- **Against M3**: under edge-to-edge, "content may draw behind the system bars, but interactive elements must stay inside the safe area" is the default contract on Android 15+; floating navigation gives up the bottom navigation container's inset reservation, so the content must take care of it itself.
- **Verification**: three-button navigation + floating navigation → the pill sits 16 dp above the navigation bar; gesture navigation → no extra blank space; floating navigation off (bottom bar mode) → visually identical to before the change (the inset has already been consumed to 0 by the scaffold).

---

## 5. Motion improvements

### M1 (P0) Page transitions: 700 ms pure crossfade → expressive + direction

- **Symptom**: `NavDisplay` receives no spec (`app/ui/VectorApp.kt:104-113`), defaulting to `fadeIn(tween(700)) togetherWith fadeOut(tween(700))`. Expressive's page-level durations are 150–500 ms; and between top-level destinations the official recommendation is **Top level** (fast out, fast in, no grouping) or **Lateral** (same level, same direction), with **Forward and backward** (push-style slide) when entering a second-level page.
- **Fix** (the specs must be used inside a non-`@Composable` lambda, so read them in the outer scope first):

```kotlin
val spatial = MaterialTheme.motionScheme.defaultSpatialSpec<IntOffset>()
val fastFx  = MaterialTheme.motionScheme.fastEffectsSpec<Float>()
val fx      = MaterialTheme.motionScheme.defaultEffectsSpec<Float>()

NavDisplay(
    backStack = navigator.backStack,
    onBack = { navigator.back() },
    transitionSpec = {                       // 同级/顶级：快、无方向（Top level）
        (fadeIn(fastFx) + scaleIn(fastFx, initialScale = 0.98f))
            .togetherWith(fadeOut(fastFx))
    },
    popTransitionSpec = {                    // 进二级：Forward and backward
        (fadeIn(fx) + slideInHorizontally(spatial) { it / 8 })
            .togetherWith(fadeOut(fx))
    },
    sizeTransform = null,
    entryDecorators = listOf(...),
    entryProvider = entryProvider { registerRoutes(navigator) },
)
```

- The exact parameter names follow nav3 1.1.5's `NavDisplay` overloads (`transitionSpec` / `popTransitionSpec` / `predictivePopTransitionSpec` / `sizeTransform`; you can also use `NavDisplay.transitionSpec {}` to attach metadata to a single route). The work is ~12 lines in 1 file with low risk; **you must check on a real device** with heavy pages like `SettingsScreen` (995 lines) to avoid "the animation ends before the content finishes drawing".

### M2 (P0, accessibility) `AmbientSurface`'s hand-written frame loop ignores "remove animations"

- **Symptom**: `ui/ambience/AmbientSurface.kt:56-71` drives itself with `withFrameNanos`, bypassing `AnimationSpec` entirely; after the system "remove animations" setting the background particles keep running, while all other Compose animations are frozen. Also, the four renderers' `isAnimating` all read `get() = true`, so the "parked" branch at `:59` is actually dead code.
- **Fix** (note: `LocalMotionDurationScale` is not a public API, do not use it; the correct way is `MotionDurationScale` from the coroutine context):

```kotlin
LaunchedEffect(kind) {
    var last = 0L
    while (true) {
        // MotionDurationScale 在 LaunchedEffect 的协程上下文里（由 WindowRecomposer 注入，
        // 且实时跟随系统「动画时长缩放」变化）。注意 withFrameNanos 的 lambda 不是挂起函数，
        // coroutineContext 只能在循环体里读，不能读进 lambda 内部。
        val scale = coroutineContext[MotionDurationScale]?.scaleFactor ?: 1f
        if (!renderer.isAnimating || scale == 0f) {
            if (last == 0L && scale == 0f) {
                // 系统关闭动画：画一帧静态画面，然后停在这个状态
                renderer.update(16f, canvasSize)
                frame += 1f
            }
            last = 0L
            awaitFrame()          // 仍每帧醒一次：设置变化后能立刻恢复
            continue
        }
        withFrameNanos { now ->
            val dt = if (last == 0L) 16f else (now - last) / 1_000_000f
            last = now
            renderer.update(dt.coerceAtMost(64f), canvasSize)
            frame += 1f
        }
    }
}
```

(In the `scale == 0f` branch, `last = 0L` makes the loop re-evaluate every frame; if you consider "waking every frame" wasteful, you can drive a state from a `Settings.Global` `ContentObserver` and rebuild the `LaunchedEffect` only when it changes.)

While you are at it, hook `isAnimating` up for real (e.g. `speed > 0f`), and add a "still" level to `AmbienceSettings` (today the only choices are "all 4 levels at full speed" and "completely empty background").

### M3 (P0) 0 occurrences of `animateItem()` across the repo

- There are 20+ lazy lists, and all insert/remove/move operations cut hard. `animateItem()` defaults to the spring family, so adding one line makes it compliant.
- Start with the ones that already have keys: `ui/logs/LogsScreen.kt:510`, `ui/store/RepoDetailsScreen.kt:559`. `itemsIndexed(shown)` at `app/ui/screens/logs/LogsScreen.kt:146` **has no key**, so a key must be added before enabling animation (otherwise glitches get amplified).
- The log page appends on a 2 s poll, so it is advisable to enable placement only and not fadeIn, otherwise it gets "noisier".

### M4 (P1) 33/37 motion points are outside the system: replacement table

Replacing hard-coded timings with the motion scheme is the highest-value step for "landing Expressive all at once" in this project:

| Current value | Location | Suggestion |
|---|---|---|
| `tween(420)` color | `ui/StatusHeader.kt:129,140` | `motionScheme.defaultEffectsSpec<Color>()` |
| `tween(420)` corner radius | `ui/StatusHeader.kt:289` | `motionScheme.defaultSpatialSpec<Float>()` |
| `infiniteRepeatable(tween(1900))` breathing | `ui/StatusHeader.kt:293-300` | remove, use a one-shot confirmation instead (M6) |
| `tween(2000, LinearEasing)` gear | `ui/StatusHeader.kt:324-326` | keep it linear (mechanical rotation is reasonable) but reduce to `tween(1200)` for a lighter feel |
| `tween(1600)` loading spinner | `app/ui/components/VectorSnackbar.kt:157-158` | replace with `LoadingIndicator` (M10) |
| `tween(320)/tween(180)` language switch | `app/ui/theme/AppLocale.kt:81-82`, `ui/locale/AppLocale.kt:70-71` | `fastFx` for the former, `fastSpatial` for the latter |
| `tween(320)/tween(220)` splash | `app/ui/screens/splash/SplashScreen.kt:116-136` | **do not touch** (coupled to the `ART_MS=320` hard gate; the comment explains it) |
| default spring (1.0/1500) | `ui/navigation/PanelBar.kt:180-181`, `ui/navigation/FloatingPanelNav.kt:366`, `ui/appearance/AppearanceSheet.kt:289`, `ui/logs/LogsScreen.kt` and 20+ others | per channel: spatial `defaultSpatial/fastSpatial`, color alpha `fastEffects` |
| `spring(MediumBouncy)` checkmark | `ui/locale/LanguageSheet.kt:147-151` | `fastSpatialSpec<Float>()` (only 0.6/800 gives the correct bounce) |

It is advisable to first extract a facade so you do not write the same thing in 20 places:

```kotlin
object VectorMotion {
    @Composable fun spatial()     = MaterialTheme.motionScheme.defaultSpatialSpec<Float>()
    @Composable fun fastSpatial() = MaterialTheme.motionScheme.fastSpatialSpec<Float>()
    @Composable fun effects()     = MaterialTheme.motionScheme.defaultEffectsSpec<Float>()
    @Composable fun fastEffects() = MaterialTheme.motionScheme.fastEffectsSpec<Float>()
}
```

### M5 (P1) The status header stuffs "color" and "shape" into the same `tween(420)`

- Color belongs to the effects channel (≈200 ms to settle), while shape/size belongs to the spatial channel (≈500 ms, with a slight overshoot). Currently a single linear 420 ms drive erases the difference between the two physics; and 420 is not on any token.
- Separated, the result looks distinctly more "expensive": the color arrives first and the shape then springs into place.

### M6 (P1) The badge's "breathing" is a permanent infinite animation

- `ui/StatusHeader.kt:293-300`: `rememberInfiniteTransition` is created unconditionally (it runs even when not Active), and when Active it goes 1.00↔1.05 over 1900 ms, so the UI always has a 3% scale jitter.
- **Against M3**: Expressive's "achieved/confirmed" is a **one-shot overshoot**; continuous pulsing belongs only to the loading state.
- **Fix**: replace it with a one-shot confirmation when the tone becomes Active:

```kotlin
val pop = remember { Animatable(1f) }
LaunchedEffect(tone) {
    if (tone == StatusTone.Active) {
        pop.snapTo(1f)
        pop.animateTo(1.12f, MaterialTheme.motionScheme.fastSpatialSpec())  // 0.6 阻尼自带回弹
        pop.animateTo(1f, MaterialTheme.motionScheme.fastSpatialSpec())
    }
}
```

### M7 (P1) Two sets of physics on one screen

- The floating ball's arc opening uses `fastSpatialSpec` (0.6/800, jelly-like), while on the same screen `FanItem`'s highlight `animateFloatAsState` uses the default 1.0/1500 (feels like an on/off switch); `PanelBar`'s lift/yield is also the default spring. Two materials appear within a single interaction.
- Fix: switch both `FanItem`'s lift and `PanelBar`'s yield to tokens (1 line each); `PanelBar`'s hide alpha goes through `fastEffectsSpec`.

### M8 (P1) Collapsible panels cut hard, and the chevron has two implementations

- Per the repo's release notes: the chevron has a rotation animation (`ui/store/RepoDetailsScreen.kt:644`), but the body just appears via `if (notesOpen)` (`:692`); the module rows (`ui/ModuleRow.kt:228,238`) and the FAQ (`app/ui/screens/about/AboutScreen.kt:484,500`) do not even rotate the chevron — they **swap the glyph**.
- Fix: add `Modifier.animateContentSize(MaterialTheme.motionScheme.defaultSpatialSpec())` to the container, and unify the chevron on `animateFloatAsState` + `Modifier.rotate`. `animateContentSize` is currently used in 0 places.

### M9 (P1) Wizard/state-machine steps have no direction

- `app/ui/screens/onboarding/OnboardingScreen.kt:85` is a whole-page hard cut on `when (step)`; the "play → spinner → done" sequence at `RootFlowScreen.kt:456-490` also swaps instantly.
- M3 specifies **Forward and backward** (push/retreat) for step-by-step flows, and container transform for in-button state changes.
- Fix: wrap the wizard in `AnimatedContent(targetState = step)` and choose forward/backward translation via `targetState > initialState`; note that page 0 is a long `WikiContent()` + `verticalScroll`, and composing two copies drops frames, so use only "fade + small translation" and **do not add SizeTransform**.

### M10 (P1) Progress/loading indicators are still the old versions

- All 10+ spots use `CircularProgressIndicator` / `LinearProgressIndicator` (`RootFlowScreen.kt:474,735,774`, `ui/logs/LogsScreen.kt:404,444`, `ui/store/RepoDetailsScreen.kt:215,402,407,421`, `app/ui/screens/web/WebScreen.kt:266`…).
- **Availability verified**: `LinearWavyProgressIndicator` is **stable in alpha25 with no opt-in required** (zero risk; recommended to switch all of them first); `LoadingIndicator` / `ContainedLoadingIndicator` / `MaterialShapes` / `ToggleButton` require `@OptIn(ExperimentalMaterial3ExpressiveApi::class)`; `ButtonGroup` / `SplitButton` / `FloatingToolbar` are **already promoted and need no opt-in** (confirmed by a per-class binary search).
- Expressive's loading indicator is shape-morphing (Circle ↔ Clover ↔ Burst) and is the most user-perceivable component, so it is advisable to try it first at `RootFlowScreen`'s "elevating privileges" spot.

### M11 (P2) The status badge's "shape" could be a real shape morph

- Today Active/Warning/Error only change the corner radius percentage (34/42/50, `ui/StatusHeader.kt:282-291`), with the number of sides and the proportions unchanged, so the three states are almost indistinguishable by shape — which contradicts the comment "state is carried by shape and motion as well as hue".
- The M3 Expressive answer is `MaterialShapes` + `Morph` (35 normalized polygons; `androidx.graphics.shapes` 1.0.1 is already a dependency):

```kotlin
val morph = remember { Morph(MaterialShapes.Square, MaterialShapes.Circle) }
val path = remember { Path() }
val shape = remember { GenericShape { _, _ -> morph.toPath(corner, path) } }
```

- Note that `rememberAnimatedShape` is a material3 **internal** API (`androidx.compose.material3.internal.AnimatedShapeKt`) and cannot be used directly; the Path must be cached with `remember`. This creates an exception to `docs/UI-GUIDELINES.md`'s "shape only from the theme scale", so it is advisable to also write a "brand shape exception list" into the guidelines.

### M12 (P2) Two quantifiable performance problems

- **Ambience allocates every frame**: `ui/ambience/SnowRenderer.kt:258,261` does `listOf(1f,-1f)` / `listOf(0.55f,-0.55f)` inside the draw loop, which with the 90-flake cap is ≈ 540 Lists/frame (120 Hz ≈ 65k/second); `MatrixRenderer.kt:350-357` does `style.copy()` + `toString()` for every glyph, about 12 columns × ~20 characters ≈ 1000+ allocations per frame. Change to `FloatArray` constants and pre-build `TextStyle`s bucketed by alpha.
- **Dual frame loops during transitions**: during the 700 ms crossfade the exiting/entering pages compose simultaneously, each with an `AmbientSurface` → 2 full-rate Canvas redraws + 2 particle simulations. Shortening the transition (M1) mitigates it; the complete solution is to add an `enabled` parameter to `AmbientSurface` and have the host pass `false` during transitions.

### M13 (P2) Two clickable texts have no press feedback

- `ui/StatusHeader.kt:192-196,209-213` removes the ripple with `indication = null`. The right fix is not to remove it but to wrap the gradient header in a `LocalRippleConfiguration` layer (`RippleConfiguration(color = onContainer.copy(alpha = .2f))`).

### M14 (structural) Two implementations of the same thing, drifting

- `FloatingPanelNav` (468 lines in app / 468 in manager-ui), `PanelBar` (448 / 516), `NavPanels`, and `LogsScreen` all have two copies; drift has already appeared: the app's `PanelBar` lacks the expressive opt-in, and the app's log list has no keys.
- Suggestion: a single implementation of each UI component + a `VectorMotion` facade, so "changing the spec" becomes mechanical grep-able work rather than hunting through 20 places.

### M15 (P2) Expressive components and type scale: available but unused

| Capability | Status (measured on alpha25) | Where to use it |
|---|---|---|
| `ButtonGroup` / `SplitButton` / `FloatingToolbar` | ✅ no opt-in needed | The appearance panel's brightness/language segments (replacing `SegmentedButton`); an alternative form for floating navigation |
| `ToggleButton` / `LoadingIndicator` / `MaterialShapes` | ✅ opt-in required | Badge shape morph (M11), loading state (M10) |
| `LinearWavyProgressIndicator` | ✅ stable | All determinate progress bars |
| `Typography.*Emphasized` (headlineMediumEmphasized and 14 others) | ✅ already on `Typography` | Status header brand text, page titles, empty-state titles (more "Expressive" than `SemiBold`) |
| `Shapes`' `largeIncreased / extraLargeIncreased / extraExtraLarge` levels | ✅ present in the library, **not set by the project** | See §6: new components fall back to M3 default corners, inconsistent with `PixelShapes` |

---

## 6. Two design-system trade-offs (not bugs, but decisions needed)

1. **"Joint corner radius 20→4" is a self-built visual language, not M3**. M3's approach is "one container block + `surfaceContainer*` layering + a shape family (8 levels)". The 20→4 joint makes every row its own Surface, which has the advantage of clear boundaries; the costs are: ① an explosion in the number of shapes (4 corners computed per row), so `animateContentSize`/shape morph are out of the question; ② the corner scale does not line up with M3's new components (see the next item). Recommendation: **keep** this language (it is already brand identity), but state in the guidelines that "joint corner radii are only used for list rows", and leave the `MaterialTheme.shapes` channel for cards/panels/new components.
2. **`PixelShapes` sets only 5 levels and misses 3**. In 1.5.0-alpha25 `Shapes` has 8 fields (`extraSmall…extraExtraLarge` + `largeIncreased/extraLargeIncreased`), and `PixelShapes` only provides 8/12/20/28/32, so **the other three levels fall back to the M3 defaults**. Expressive's new components (large buttons, toolbar, split button) use `ButtonShapes` derived from `largeIncreased/extraLargeIncreased` — so old and new components will have inconsistent corners. One addition fixes it:

```kotlin
private val PixelShapes = Shapes(
    extraSmall = RoundedCornerShape(8.dp),
    small = RoundedCornerShape(12.dp),
    medium = RoundedCornerShape(20.dp),
    large = RoundedCornerShape(28.dp),
    extraLarge = RoundedCornerShape(32.dp),
    largeIncreased = RoundedCornerShape(24.dp),      // 20 与 28 之间
    extraLargeIncreased = RoundedCornerShape(36.dp), // 与 32/48 衔接
    extraExtraLarge = RoundedCornerShape(48.dp),     // M3 规范值
)
```

---

## 7. Landing roadmap

**Iteration 1 "low cost, high perception" (≈1–2 person-days, all low risk)**
M1 page transitions → M2 remove-animation compliance → M5 status header per channel → M7 unified physics on one screen → M3 `animateItem` → C1 system bar icons → C2/C3 contrast and hard-coded colors → C16 update the guidelines document.

**Iteration 2 "color correctness" (≈2 person-days)**
C4 fixed roles → C5 error hue → C6 chroma upper bound → C7 AMOLED fill-in → C13/C14 edge cases and first frame → C9 theme transition → C12 real tonal preview.
In this iteration, evaluate "whether to introduce material-color-utilities": it solves C4/C5/C6/C8/C15 at once, at the cost of a ~50 KB dependency plus a change in appearance.

**Iteration 3 "Expressive form" (≈3–5 person-days, needs design involvement)**
M10 wavy/loading → M15 Expressive components and Emphasized type scale → M8 collapse animation → M9 wizard shared axis → M11 shape morph → M1's container transform (repo card → details) → the shape-system decision in §6.

---

## 8. Verification checklist (mandatory after changes)

- [ ] Real device: dark + AMOLED + `fontScale 1.3` (or even 1.5) with no truncation/overlap (an existing requirement in `docs/UI-GUIDELINES.md:144`)
- [ ] Developer options "Animator duration scale = off": all page transitions, lists and ambience should be static but still interactive
- [ ] System dark + App Light / system light + App Dark: status bar and navigation bar icons must be discernible (C1)
- [ ] Cold start with "App Dark + system Light": no white flash (C14)
- [ ] 8 presets × light/dark × AMOLED: main pairing contrast ≥4.5:1; the `error` color must not lean magenta (C5)
- [ ] Drag the color wheel from the center to the rim and release: the thumb must not spring back (C11)
- [ ] While switching themes, observe: no instant jump (C9), and no "one frame of the old theme left over"
- [ ] At `fontScale 1.5` the fan navigation labels (`FAN_LABEL_ROOM = 22.dp`) must not overflow (measure again after M10's geometry constant change)

---

## Appendix A: evidence index (key line numbers)

| Topic | Location |
|---|---|
| Theme assembly / motion scheme | `app/ui/theme/Theme.kt:39-66` |
| Seed generator (role table, chroma, error) | `ui/theme/SeedScheme.kt:64-78, 80-157, 162-169` |
| AMOLED blackening | `ui/theme/AmoledScheme.kt:17-27` |
| Dynamic color switch / default | `app/data/repository/SettingsRepository.kt:30`, `ui/appearance/AppearanceSettings.kt:15` |
| Color panel (presets/color wheel/preview) | `ui/appearance/AppearanceSheet.kt:186-279, 320-364` |
| Color wheel | `ui/ColorWheel.kt:56-115, 142-167` |
| Status header (color/shape/breathing/gear) | `ui/StatusHeader.kt:121-142, 282-338, 386-395` |
| Page transitions | `app/ui/VectorApp.kt:104-113` |
| Floating-ball navigation (token usage) | `ui/navigation/FloatingPanelNav.kt:146-156, 366, 381` |
| Panel bar dragging | `ui/navigation/PanelBar.kt:180-181, 269` |
| Ambience frame loop | `ui/ambience/AmbientSurface.kt:56-71, 117-121` |
| Ambience per-frame allocations | `ui/ambience/SnowRenderer.kt:258,261`, `MatrixRenderer.kt:350-357` |
| Collapsible panels / chevrons | `ui/store/RepoDetailsScreen.kt:644,692`, `ui/ModuleRow.kt:228,238`, `app/ui/screens/about/AboutScreen.kt:484,500` |
| Wizard steps | `app/ui/screens/onboarding/OnboardingScreen.kt:85` |
| Hard-coded colors | `app/ui/components/AnnouncerCard.kt:147-171`, `app/ui/screens/rootflow/RootFlowScreen.kt:477-480` |
| Text alpha / outline as text color | `ui/ApiBadge.kt:31`, `ui/logs/StackTrace.kt:175`, `ui/StatusHeader.kt:201`, `ui/logs/LogRows.kt:204,418` |
| System bars / first frame | `app/ui/MainActivity.kt:36`, `app/src/main/res/values/themes.xml` |
| Bottom inset in floating navigation mode (C17) | `app/ui/VectorApp.kt:104` (`NavDisplay` gains `navigationBarsPadding`), `app/ui/screens/logs/LogsScreen.kt:186`, `ui/logs/LogsScreen.kt:534` |
| Guidelines document | `docs/UI-GUIDELINES.md` (§2.2's segmented button prohibition is outdated) |

## Appendix B: references

- M3 color roles and surface/fixed semantics: <https://m3.material.io/styles/color/roles>
- M3 color system (HCT, three contrast levels): <https://m3.material.io/styles/color/system>
- MCU source (tone/ContrastCurve/Scheme variants): <https://github.com/material-foundation/material-color-utilities>
- M3 motion overview (spring system): <https://m3.material.io/styles/motion/overview>
- Official spring curves and nominal duration table: <https://m3.material.io/styles/motion/overview/specs>
- Duration/easing tokens (officially declared no longer maintained): <https://m3.material.io/styles/motion/easing-and-duration/tokens-specs>
- The six transition patterns (current naming): <https://m3.material.io/styles/motion/transitions>
- Expressive launch blog (35 shapes, 14 components, motion physics): <https://m3.material.io/blog/building-with-m3-expressive>
- Compose material3 release notes (versions where expressive APIs graduated): <https://developer.android.com/jetpack/androidx/releases/compose-material3>
- Android dynamic color: <https://developer.android.com/develop/ui/views/theming/dynamic-colors>
- `MotionDurationScale` / WindowRecomposer source: <https://github.com/androidx/androidx/blob/androidx-main/compose/ui/ui/src/androidMain/kotlin/androidx/compose/ui/platform/WindowRecomposer.android.kt>

> **Note on the source of the numbers**: all spring parameters, duration/easing tokens, `ColorScheme` role lists and the opt-in status of expressive components in this document are taken from lookups in the `material3-android-1.5.0-alpha25`, `compose-ui 1.12.0-beta01` and `navigation3-ui 1.1.5` artifacts in the local Gradle cache; color values were recomputed with a script ported line by line from `SeedScheme.kt` (default seed `#6ABFCF`), and the tone pairings are independent of the seed, applying to all 8 presets.

---

*Generated: 2026-11-28 · review baseline `main` @ `e50fab7` · read-only review, no source code was modified*
