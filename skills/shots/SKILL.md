---
name: shots
description: >
  CAPTURES screens from the running app (iOS, Android, web), reusing `dev:launch`'s discovery and
  never restarting a server that is up. Current screen by default; the project's own screen-walking
  automation for a full set; a UI matrix (widths, themes, font sizes, direction) and before/after
  pairs for UI changes; store mode derives every App Store slot from one native capture.
  Trigger on: "take a screenshot", "screenshot the app", "capture every screen", "before and after",
  "screenshots at 390 and 1280", "app store screenshots", "play store screenshots", "resize the
  screenshots". Not the Phase 11 evidence pass: that is `dev:verify`, which delegates capture here.
allowed-tools: ["Bash(xcrun simctl list:*)", "Bash(adb devices:*)"]
---

# shots — capture screens from the running app

A **tool**, not a phase: it reads none of `shared/pipeline.md`. Third verb of the family —
`launch` starts it, `launch-kill` stops it, `shots` shoots it.

**Not `dev:verify`.** Phase 11 gathers *evidence for a claim* and owns the reasoning about what to
prove. This owns the *mechanics of capture* and nothing else. Phase 11 delegates here.

## Phase 1 — Arguments

| Token | Meaning | Default |
|---|---|---|
| `ios` / `android` / `web` | Restrict to one platform | every platform `launch` 2.2 detects |
| `store` | Capture native, then derive **every** iPhone slot in Phase 5's table, locale-sorted | plain capture |
| `flow` / `current` | Force the driven suite / force a single shot | auto (Phase 4) |
| `dry` | Report the plan, capture nothing | capture |
| `matrix` | Web: every cell of the UI matrix (4.3) for the current page or the pages named | off |
| `compare [<base>]` | Web: the matrix on the base branch AND this branch, paired before/after (4.3) | base = pre-prod branch from `entry.md` |
| A path | Output directory | `./shots/<platform>/` |

## Phase 2 — Discover — *point, do not restate*

Read `skills/launch/SKILL.md` (2.0–2.2a) and the reference file for each detected platform under `skills/launch/references/` (`ios.md` 2.3, `android.md` 2.4, `web.md` 2.5–2.6) and use unchanged:

| From `dev:launch` | For |
|---|---|
| **2.0** | the three resolution rules — **this skill is where two of the three were found**, so it must not re-learn them |
| **2.1** | `$PROJECT_ROOT` — worktree-safe (`git rev-parse --show-toplevel` first) |
| **2.2** | which platforms exist, and its precedence rules |
| **2.3.0** | **resolving the Xcode toolchain** — `xcrun simctl` fails outright when `xcode-select` points at Command Line Tools, even with Xcode installed |
| **2.3 / 2.4** | iOS scheme + bundle ID · Android package + activity |
| **2.2a** | the project's DECLARED entry points — `.vscode`, `.xcscheme`, `.idea/runConfigurations` |
| **2.6.2 / 2.6.3** | the web launch script and its port |

Two copies of project discovery drift, and a drift here captures the wrong app. Fix discovery in
`dev:launch`; both read it.

## Phase 3 — Make sure it is running — *point again*

Read `skills/launch/SKILL.md` Phase 3 and the platform's run path in its reference file (3A–3F), and use them to get the app up.

**Inherit 3F.1 exactly: if something is already listening, reuse it and start nothing.** A capture
must never restart the developer's app — a launch script that frees the port first would kill their
process to take a picture of it. Record whether *this* run started anything; Phase 6 depends on it.

## Phase 4 — Capture

Choose the mode per platform. **Prefer the project's own screen-walking automation** — the same rule
`launch` applies to launch scripts, for the same reason: it knows the screens, the order and the
seed data, and you do not.

| Platform | Current screen | Driven flow — when the project has one |
|---|---|---|
| iOS sim | `xcrun simctl io booted screenshot "$OUT/$NAME.png"` | screenshot UITest scheme · `fastlane snapshot` |
| iOS device | the UITest suite (no direct `simctl` equivalent) | same |
| Android | `"$ADB" exec-out screencap -p > "$OUT/$NAME.png"` | UI Automator / Espresso suite |
| Web | Chrome DevTools MCP `take_screenshot` | Playwright / Cypress spec |

Detect a driven flow by presence, in this order: `Snapfile`/`Fastfile` → a screenshot UITest
**scheme** (in `project.yml` or `xcodebuild -list`) → `SnapshotHelper.swift` with no scheme wired →
a Playwright/Cypress config. Nothing found → current-screen capture, which always works.

**Resolve `adb` before using it — it is routinely installed but not on `PATH`:**

```bash
ADB=$(command -v adb || echo "${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools/adb")
[ -x "$ADB" ] || { echo "adb not found — install Android platform-tools"; }
```

> **2026-08-05, found before this skill ever ran.** On this machine `command -v adb` fails while
> `~/Library/Android/sdk/platform-tools/adb` exists and works. A bare `adb` would have reported
> "Android not available" on a machine where Android tooling is fully installed — a false negative,
> which is worse than an error. `dev:launch` already resolves the emulator this way (its 3C.1);
> this is the same fallback for the same reason.

**Multiple devices connected:** `"$ADB" -s <serial>` / `xcrun simctl io <udid>`. Never let the
target be implicit when more than one exists — say which was used, in the report.

### 4.1 — A disabled screenshot scheme is enabled automatically

When the suite exists but its scheme is commented out, uncomment it, run `xcodegen generate`, and
**print the diff you applied**. Then capture.

> **Deliberate divergence, decided 2026-08-05.** `dev:launch`'s Rules say *"Do NOT modify project
> files"* and *"Do NOT run `xcodegen generate` automatically"*. This skill overrides both, on the
> user's explicit instruction, because a commented-out scheme is the single thing standing between a
> complete ordered screenshot set and nothing at all. The divergence is written here rather than
> left implicit so the family does not silently contradict itself — and the diff is always printed,
> so the change never surfaces later as an unexplained edit in a working tree.

### 4.2 — Locales

The driven suites handle locale themselves (`snapshot` writes `ar-SA/`, `en-US/`). For
current-screen capture, relaunch the app per locale rather than resizing or re-labelling after
the fact:

```bash
xcrun simctl launch booted "$BUNDLE_ID" -AppleLanguages "(ar)" -AppleLocale ar_SA
```

### 4.3 — UI matrix and before/after (web)

A UI change is only checked when every combination the users actually run has been looked at.
The matrix comes from the project's `.devdesk/run.json` → `"ui_matrix"`, and falls back to:

```json
"ui_matrix": { "widths": [390, 1280], "themes": ["light", "dark"], "font_scales": [1], "pages": ["/"] }
```

A project adds what it has: extra themes by the name its own switch uses, a larger font scale
(e.g. `1.155`), more pages. For each page × width × theme × font scale, through Chrome DevTools MCP:
`resize_page` to the width (height 900), set the theme and font scale the way the app does (its own
setting, class or storage key; `emulate` for `prefers-color-scheme` only when the app follows it),
reload, wait for data rather than the loading skeleton, then `take_screenshot` (full page) to
`$OUT/<page>/<width>-<theme>-<scale>.png`.

After every capture, run this check with `evaluate_script` and put its result beside the image:

```js
() => {
  const de = document.scrollingElement, hasRtl = /[\u0590-\u08FF]/, hasLatin = /[A-Za-z]/;
  const clipped = [...document.querySelectorAll('body *')].filter(e => {
    const s = getComputedStyle(e);
    return e.children.length === 0 && e.textContent.trim() && /hidden|clip/.test(s.overflow + s.overflowX)
      && e.scrollWidth > e.clientWidth + 1 && !/ellipsis/.test(s.textOverflow);
  }).length;
  const mixed = [...document.querySelectorAll('body *')].filter(e => e.children.length === 0
    && hasRtl.test(e.textContent) && hasLatin.test(e.textContent)
    && !e.closest('bdi') && getComputedStyle(e).unicodeBidi !== 'isolate').length;
  return { hscroll: de.scrollWidth > de.clientWidth, clipped, unisolatedMixedText: mixed,
           dir: document.documentElement.dir || 'ltr' };
}
```

`hscroll: true` or `clipped > 0` is a ❌ row in `dev:verify`, not a note. `unisolatedMixedText` counts
leaf elements mixing right-to-left and Latin text with no `<bdi>` or `unicode-bidi: isolate`;
report the count and look at those spots in the image, since not every one renders wrong.

**`compare`** captures the same matrix twice. Before: the base branch, run from a temporary worktree
(`git worktree add <tmp> origin/<base>`), launched through `dev:launch` on its own free port, so the
developer's server is never touched. After: this branch. Name the pair
`<page>/<width>-<theme>-<scale>.before.png` / `.after.png`. Stop what you launched for the base and
remove the worktree you added (Phase 6); nothing else.

## Phase 5 — Store mode: capture the largest natively, DERIVE the rest

**Capture on the biggest device the toolchain offers, then derive every other iPhone slot from that
one image.** One native capture, one derivation per slot, no second run of the app.

**A listing has SLOTS, not a size.** This is the correction that makes the phase automatic: an
"older" size is not a retired size, it is a *different slot*, and the one your listing exposes is
not something you can infer from the device you own. Producing only the size you captured is
therefore a coin flip on whether it uploads at all.

| Slot | Accepted (portrait) | Native on |
|---|---|---|
| 6.9" | `1320×2868` · `1290×2796` | iPhone 17 / 16 Pro Max — **capture here** |
| 6.5" | `1284×2778` · `1242×2688` | 12–14 Pro Max, XS Max — no longer shipped as simulators |
| 6.1" | `1206×2622` · `1179×2556` | the non-Max Pro of the same years |

Landscape is each pair transposed. The table is a **starting point that goes stale** — it is Apple's
list, not yours, so when a slot rejects an upload, believe the slot and add the row.

### Derive by scale-then-crop — never `-z`

```bash
# 1. proportional scale to the target WIDTH — aspect preserved exactly, nothing stretched
sips --resampleWidth "$W" "$SRC" --out "$OUT/$name"
# 2. centred crop of the few pixels of height that overshoot. `-c` takes HEIGHT then WIDTH
sips -c "$H" "$W" "$OUT/$name"
```

Neighbouring iPhone slots differ in aspect by well under 1%, so step 2 removes a handful of rows —
6 pixels top and bottom on a 2790px image, invisible. `-z H W` would instead force both dimensions
and stretch the whole frame by that same fraction. **The 1% aspect check still applies**: if the
delta is larger than that, the two slots are not neighbours and a crop would eat content — stop and
say so.

- **Never overwrite the source.** Derive into a directory named for the slot
  (`appstore-6.5-1284x2778/`), so which file is native and which is derived is legible without
  opening either. `sips` with no `--out` edits in place and the original is unrecoverable.
- **Derive DOWNWARD only.** Upscaling invents detail and softens type. If the required slot is
  bigger than anything you can capture, say so — do not quietly enlarge.
- **Verify the output dimensions after writing**, per slot. A `sips` that silently no-ops leaves a
  file of the wrong size with a confident name on it.

Then sort into locale folders and preserve ordering — App Store Connect displays by filename, which
is exactly why the driven suites name tests `test01_…`, `test06_…`. Keep those prefixes.

## Phase 6 — Report, then tear down what *you* started

```
## shots: <project>
iOS sim (iPhone 17 Pro Max, 1320×2868 native)  driven suite, 6 screens × ar,en  -> shots/ios/
  derived 6.5"  1284×2778  scale+crop 12px  -> shots/ios/appstore-6.5-1284x2778/
  derived 6.1"  1206×2622  scale+crop  9px  -> shots/ios/appstore-6.1-1206x2622/
Android (emulator-5554)                        current screen ×1                -> shots/android/
Web                                            reused :3007, started nothing    -> shots/web/

project.yml: screenshot scheme enabled (diff printed above), xcodegen re-run
Teardown: simulator left booted (yours) · dev server untouched (already up)
```

**Report the derivation, never just the count.** Which size is native and which was resampled is
the one thing the files cannot say for themselves, and it decides which set to upload when a slot
complains.

**Stop only what this run started**, by delegating to `dev:launch-kill`. Anything that was already
up is reported as untouched and never stopped. An unreported leftover is the process still running
tomorrow.

## Never

- **Restart a running app to photograph it.** Reuse it (Phase 3 / `launch` 3F.1).
- **Overwrite a source image.** Derived sizes go in their own per-slot directory.
- **Resize with `-z`**, which forces both dimensions and stretches. Scale to the width, crop the
  height (Phase 5) — and only when the aspect delta is under 1%.
- **Upscale to reach a slot.** Derive downward from the largest native capture, or say you cannot.
- **Treat Phase 5's size table as authoritative.** It is Apple's list, it goes stale, and this file
  cannot know when. A slot that rejects an upload outranks the table — believe it, add the row.
  (This replaces the older *"never hard-code store dimensions"*, which forbade writing the sizes
  down at all and so left every run to rediscover them, one rejected upload at a time.)
- **Capture with an implicit target** when several devices are connected.
- **Claim a screen was captured without checking the file exists and is non-zero** — and, for a
  derived file, without re-reading its dimensions.

## Known limits

| | |
|---|---|
| iOS **device** current-screen capture | No `simctl io` equivalent; needs the UITest suite. Simulator only for one-shot |
| Android locale switching | No clean per-launch flag like iOS; needs a device settings change. Driven suites handle it, one-shot does not |
| Store-size validation | Offline, the skill cannot know Apple's *current* accepted list, nor **which slots a given listing exposes** — that is per-app and lives in App Store Connect. Phase 5 answers it by covering every iPhone slot in the table rather than guessing which one is wanted; a slot outside the table still needs one rejected upload to discover |
| Deriving across device *families* | Only iPhone slots are derived. iPad aspect ratios are nowhere near iPhone's, so the under-1% crop rule refuses them by design — iPad needs its own native capture |
| Web full-page vs viewport | Chrome DevTools MCP captures the viewport by default; a full-page shot must be asked for explicitly |

## Status

**Proven 2026-08-11:** the iPhone derivation — five frames scaled 1320→1284 and cropped to
1284 × 2778, dimensions re-read per file, sources intact at 1320 × 2868, no content clipped.

**Undated, therefore unproven:** every driven-flow path (iOS UITest, Android suite, Playwright), the
Android one-shot (no device attached at the time), the locale relaunch, and the **6.1" row** of
Phase 5's table — only the 6.5" derivation has been run against a real listing.

The incidents behind these rules: `~/.claude/.dev-root/docs/history/shots.md`.
