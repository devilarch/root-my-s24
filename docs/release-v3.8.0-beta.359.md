# RootMyS24 v3.8.0-beta.359

beta prerelease. **Purely a Material 3 Expressive UI rework** (UI only; the exploit engine / payloads / drivers are untouched).

> Built from the `refactor/md3e` branch, with `target_commitish` pointing at it. Functionality matches v3.8.0-beta.1;
> changes are limited to the presentation layer of the UI. The signing is the same as the stable build (`CN=S9280Root`), so it installs over the top directly.

## UI: pure MD3E

The theme layer was already `MaterialExpressiveTheme` + `MotionScheme.expressive()` + 8 tiers of expressive shapes;
this release brings the **screen component layer** into the Expressive language as well:

- **Home page status badge**: `root complete` goes from a static rounded box to `MaterialShapes` + `Morph` shape morphing
  (Circle → Cookie9Sided), driven by the spatial motion channel
- **Settings page "Common / Advanced" switch**: from two separate `FilterChip`s to joined `ToggleButton`s
  (connected leading/trailing shapes), the selected item morphing into a pill that shares the same container edge
- **About page main heading**: switched to the `titleLargeEmphasized` type scale (editable emissive weight), the version number stays monospace
- **Onboarding step transitions**: `AnimatedContent` shared-axis transitions (horizontal slide + fade), with motion specs taken from `motionScheme`
- **Language switch / log page soft reboot button**: hand-written `tween` replaced by the expressive effects/spatial channels
- **Log page**: list items gain `animateItem()`; the 6 action buttons at the top switch to `FlowRow` for automatic wrapping,
  fixing the trailing "Clear" being pushed off screen and text being clipped into vertical layout on narrow screens

Design language kept: the ambience particle background, and the 20→4 jointed corner radius on list rows (brand identity, the trade-off in review §6);
the splash and snackbar progress bars keep their hand-written animation because they are coupled to the timing gate/linear countdown.

## Compatibility

- engine, payloads, KSU driver and the statistics reporting endpoint are all unchanged
- the supported model / firmware list is the same as v3.8.0-beta.1
- versionCode 359, four flavors: s24 / all / fold / exp

## Verification

- Installed on a real SM-S9280 / S9280ZHS6EZJ1 (One UI 9.0, Android 17): the home page / settings / About / log pages
  render correctly in dark mode + AMOLED, with no clipping, no overlap and no crashes
- every flavor is validated for version and signature by `tools/release_flavors.py`
