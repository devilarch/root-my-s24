# UI Design Guidelines (read this before changing the UI)

> The only purpose of this document: **stop guessing corner radii and sizes again every time you change the UI**.
> Every value comes from the current code (`ui/theme/Theme.kt` + `ui/components/*` + `ui/screens/*`),
> so copy the table below when changing the UI, and do not improvise a `16.dp` on the spot.

## 0. Three iron rules

1. **Use only one corner-radius scale**: `8 / 12 / 20 / 28 / 32` (see the table below); any other value must be justified in the PR.
2. **A `GroupedRow` may hold only one `ListItem` in a row** — it is `Surface { content() }`, and a Surface is a `Box` inside,
   so putting two children in it makes them **overlap** (actually hit in 2026-11: two rows of text on the settings page stacked on top of each other).
3. **Use only multiples of 4 for spacing** (2/4/8/12/16/20/24); 6/10/14 are allowed only in compact inline layouts (such as a text block inside a card).

## 1. Corner-radius scale

`MaterialTheme.shapes` is already defined in the theme (`ui/theme/Theme.kt`). **Prefer the token in code, do not write bare dp**:

- Card / bubble → `MaterialTheme.shapes.medium`
- Small hint block / chip → `MaterialTheme.shapes.small`
- Search box → `MaterialTheme.shapes.large`
- Bottom panel → `MaterialTheme.shapes.extraLarge`

Bare dp is still allowed in **only four kinds of exception** (all explained in the table below and in §1.1/§1.2):
① the row-card "joint" corner-radius formula (20→4); ② Markdown code blocks 4/6; ③ the 72dp icon base 16; ④ badges 8/10.

| Token | Value | Where it is used |

| Token | Value | Where it is used |
|---|---|---|
| `shapes.extraSmall` | **8 dp** | Small labels, code blocks, Markdown inline elements |
| `shapes.small` | **12 dp** | Hint bar / description block (such as the compatibility-range hint on the model page) |
| `shapes.medium` | **20 dp** | **Default for cards** (announcement card, Snackbar, list container, settings card) |
| `shapes.large` | **28 dp** | Large containers: search box (pill), bottom panel |
| `shapes.extraLarge` | **32 dp** | Top corner radius of a full-screen/half-screen sheet |

### 1.1 The "joint corner radius" of a card made of rows

A list card is not one solid block, it is **one `Surface` per row**, assembling the large radius from `index/count`:

| Position | Top corner radius | Bottom corner radius |
|---|---|---|
| First row (`index == 0`) | 20 dp | 4 dp |
| Middle rows | 4 dp | 4 dp |
| Last row (`index == count - 1`) | 4 dp | 20 dp |
| Single-row card (`count == 1`) | 20 dp | 20 dp |

```kotlin
private fun GroupedRow(index: Int, count: Int, content: @Composable () -> Unit) {
    val shape = RoundedCornerShape(
        topStart = if (index == 0) 20.dp else 4.dp,
        topEnd   = if (index == 0) 20.dp else 4.dp,
        bottomStart = if (index == count - 1) 20.dp else 4.dp,
        bottomEnd   = if (index == count - 1) 20.dp else 4.dp,
    )
    Surface(shape = shape, color = MaterialTheme.colorScheme.surfaceContainer) { content() }
}
```

**Row spacing is supplied by the caller**: `Arrangement.spacedBy(4.dp)` (17 places across the codebase use it, do not write 6/8 yourself).

### 1.2 Corner radii that MaterialTheme does not own

| Element | Corner radius | Description |
|---|---|---|
| App icon / avatar base | 16 dp (72 dp icon) | The `.clip(...)` in `AboutScreen`, `DonateScreen` |
| Small badge / status pill | 10–12 dp | Status labels on the model page |
| Code block / inline code | 4–6 dp (Markdown) | `ui/components/Markdown.kt` |
| Toast / Snackbar bubble | 20 dp | `VectorSnackbar` |
| Status badge / chip | 8–12 dp | `TestStateChip` uses 8 dp (`shapes.extraSmall`), label types 10–12 dp |

## 2. Sizes and spacing

### 2.1 Page skeleton

| Item | Value | Remark |
|---|---|---|
| Page horizontal padding | **16 dp** | 25 places use `padding(horizontal = 16.dp)`, this is the default |
| Between sections | 16 dp (`SectionLabel` carries its own `top = 16.dp`) | |
| Between cards | 4–8 dp | Rows within the same card 4 dp; different cards 8 dp |
| Inside a card | 16 dp (horizontal); 10–12 dp top and bottom | What `ListItem` carries itself is the default |
| Bottom whitespace of a list | 24 dp | `Spacer(Modifier.height(24.dp))` |

### 2.2 Component sizes

| Component | Size |
|---|---|
| Touch target | **≥ 48 dp** (`IconButton` / `Switch` / row height all satisfy this, do not squash a row below 40) |
| `ListItem` single row | Default 56 dp; with `supportingContent` ≈ 72 dp |
| Icon (inline) | **20 dp** (`AnnouncerCard`) or **24 dp** (`ListItem.leadingContent`) |
| Icon (empty state / header image) | 72 dp |
| Search box | 56 dp tall, corner radius **28 dp** (pill) |
| `FilterChip` | Material default (32 dp tall), horizontal `spacedBy(8.dp)` |
| Segmented buttons | `SingleChoiceSegmentedButtonRow` + `SegmentedButton` (available since material3 1.5.0-alpha25, `AppearanceSheet` uses it); lightweight cases with three or fewer choices can also be assembled from `FilterChip` |
| `Switch` toggle | Material default, do not customize the size |

### 2.3 Text

| Purpose | Style |
|---|---|
| Page title (Banner main title) | `headlineMedium` |
| Page subtitle | `bodyMedium` + `onSurfaceVariant` |
| Section label (`SectionLabel`) | `titleSmall` + **`colorScheme.primary`**, `padding(top = 16.dp, bottom = 4.dp)` |
| Card title | `bodyLarge` (`ListItem` default) |
| Card description | `bodyMedium` + `onSurfaceVariant` |
| Secondary/status text | `labelSmall` or `bodySmall` + `onSurfaceVariant` |
| Monospace (version number/hash) | `VectorMono` (`ui/theme`) |

## 3. Color

- **Use `MaterialTheme.colorScheme.*` only**, do not hard-code `Color(0xFF...)` (the theme supports dynamic color / AMOLED / a custom seed color).
- Card background: `surfaceContainer`; rows inside a card (inside `GroupedRow`) use `cardRowColors = ListItemDefaults.colors(containerColor = Color.Transparent)`, to avoid stacking two layers of color.
- Selected state: `secondaryContainer` (panel) / `primaryContainer` (emphasis card).
- Error/warning: `errorContainer` + `onErrorContainer`.
- Disabled/secondary: `onSurfaceVariant`.

## 4. Standard components (use them directly, do not rewrite them)

| Component | File | Description |
|---|---|---|
| `BannerHeader` | `ui/components/BannerHeader.kt` | Page top title: `headlineMedium` + `bodyMedium`, `vertical = 20.dp, horizontal = 4.dp` |
| `AnnouncerCard` | `ui/components/AnnouncerCard.kt` | Announcement card: 20 dp corner radius, `spacedBy(8.dp)`, 20 dp icon |
| `VectorAlertDialog` | `ui/components/VectorAlertDialog.kt` | Unified dialog |
| `VectorSnackbar` | `ui/components/VectorSnackbar.kt` | 20 dp corner-radius bubble |
| `SectionLabel` | Private inside each Screen | See §2.3; copy this implementation for a new page, do not start another style |
| `GroupedRow` | Private inside each Screen | See §1.1; **one row per group** |

## 5. Common mistakes (all of them really happened in this repository)

1. ❌ Stuffing two `ListItem`s into one `GroupedRow` → **the two rows overlap**. Split it into two `GroupedRow`s.
2. ❌ Using `RoundedCornerShape(16.dp)` for a card → cards are **20 dp**, 16 is only used for the icon base.
3. ❌ `spacedBy(6.dp)` / `spacedBy(10.dp)` between rows → **4 dp** uniformly.
4. ❌ Writing page padding as 12/14/24 → **16 dp** by default, only special narrow layouts use 12.
5. ❌ Stacking two children in a `Box` not for alignment but as a "sequential layout" → whenever you need sequence, always use a `Column`.
6. ❌ Hard-coding colors → use `colorScheme` (otherwise it goes blind in dark mode/AMOLED).
7. ❌ Bottom-anchored tappable elements (pill / FAB / bottom action bar) using `align(BottomCenter|BottomEnd)` + fixed padding directly → **in floating-navigation mode they get covered by the system three-button navigation bar or the gesture bar**. You must add `Modifier.navigationBarsPadding()` (see §5.8).
8. ❌ Using `SegmentedButton` → it is fine now (since 1.5.0-alpha25), the old ban has been withdrawn.


### 5.8 Floating-navigation mode and the system bars (actually hit in 2026-11)

"Floating navigation" (the ball in Settings) goes through `NavigationSuiteType.None`: in this mode `NavigationSuiteScaffold`
**consumes no `WindowInsets` at all, and also reserves no height for the bottom system navigation bar** (scaffold source `consumeWindowInsets(NoWindowInsets)`).
So the content keeps spreading down to the bottom edge of the window, and the three-button navigation bar (48 dp) covers the bottom-anchored elements — that is how the "soft reboot" pill on the log page got hit,
and the same goes for the last row of a list and the navigation FAB.

Conventions:
- The shell has already added `Modifier.navigationBarsPadding()` to `NavDisplay` in `VectorApp` (that padding is 0 in navigation-bar/navigation-rail mode),
  so pages **generally do not need to write it again**; the floating ball is a sibling node of `NavDisplay` and is still positioned by `safeDrawing`, so it is unaffected.
- But a **self-drawn overlay** (something that does not go through `NavDisplay`, or that has to float above the window detached from the page skeleton) must add
  `Modifier.navigationBarsPadding()` itself — what it relies on is the fact that "the outer layer has already consumed the inset", and that still holds when the outer layer changes.
- How to judge: turn floating navigation on in Settings + switch the system to three-button navigation, and see whether the bottom-anchored elements overlap the navigation bar;
  then switch to gesture navigation and confirm that no extra strip of blank space appears.

## 6. Checklist before changing the UI

- [ ] Do the corner radii come from the table in §1, with no new values?
- [ ] Does each `GroupedRow` hold only one row in a row, with `index/count` matching the card it is in?
- [ ] Is the spacing a multiple of 4, and the page horizontal padding 16 dp?
- [ ] Do all colors go through `MaterialTheme.colorScheme`?
- [ ] Do new components reuse `BannerHeader` / `SectionLabel` / `GroupedRow`?
- [ ] Have you looked at it on a real device: any truncation/overlap in dark mode + AMOLED + large font (`fontScale 1.3`)?
- [ ] With floating navigation + system three-button navigation, are the bottom-anchored elements covered by the navigation bar (see §5.8)?

## 7. Related files

```
app/src/main/kotlin/cn/nanoturtle/rootmys9280/manager/ui/
├── theme/Theme.kt            # Shapes / 颜色方案 / 动态取色 / AMOLED
├── theme/Type.kt             # 字体与 VectorMono
├── components/               # BannerHeader / AnnouncerCard / VectorSnackbar / Markdown ...
├── screens/home|rootflow|settings|about|logs|wiki|donate|feedback|onboarding/
└── firmware/FirmwareSelectActivity.kt
```
