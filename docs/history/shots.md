# dev:shots — history

Moved out of `skills/shots/SKILL.md` on 2026-12-09 (ADR 0068): the incidents
behind its rules. The skill keeps only what is proven and what is not.

**2026-08-05 — replaces `appstore-screenshots`, which had four defects.** That skill was 53 lines of
manual post-processing, and it existed only because a real project's screenshot automation — 11 ordered
UITests, a `SnapshotHelper`, a seeder — was unreachable behind a commented-out scheme. Both of its
steps were compensating for not running the suite.

1. `for f in *.png; do sips -z 2778 1284 "$f"; done` — **overwrote every original in place**, with
   no backup and no undo.
2. `-z` forces exact dimensions, so any source with a different aspect ratio was **silently
   stretched**.
3. `1284 × 2778` was **hard-coded**; Apple's primary requirement had already moved to 6.9".
   **Half wrong, corrected 2026-08-11 — see the third entry.** The number was hard-coded, which is a
   real fault. But it was never a *dead* size: 1284 × 2778 is the 6.5" slot, still accepted, and
   reading this line as "that size is obsolete" is what later justified deleting the resize step
   outright and shipping a set that only fitted one slot.
4. Ordering was lost, though the suite's `test01_…` prefixes existed precisely to preserve it.

Fixed structurally rather than patched: capture natively on a correctly-sized device, and the resize
step — with all three of its bugs — stops existing. **Superseded 2026-08-11:** a native capture is
still the right *source*, but it cannot be the only output, because no shipping simulator has a
native 6.5" resolution.

**2026-08-05 — the iOS one-shot path, run for real.** Booted `iPhone 17 Pro Max`, captured with
`xcrun simctl io booted screenshot`:

```
1320 × 2868   ratio 0.46025   ← Apple's 6.9" size, correct with no post-processing
```

The old skill's `sips -z 2778 1284` would have taken that and forced it to `1284 × 2778`
(ratio 0.46220) — a **0.42% aspect distortion, applied in place over the only copy**, turning a
currently-correct asset into an older size. This is the whole redesign in one measurement: choosing
the device removes the resize step and all three of its bugs at once. Simulator was booted by this
run and shut down by it.

**2026-08-11 — "pick the device, do not resize" was right about the METHOD and wrong about the
OUTPUT.** A full five-screen set was captured natively at 1320 × 2868, verified frame by frame, and
handed over. App Store Connect rejected all five:

> Screenshots dimensions should be: 1242 × 2688px, 2688 × 1242px, 1284 × 2778px or 2778 × 1284px

Those four are the **6.5" slot**, and the listing exposed that slot rather than 6.9". Three things
follow, and they are why Phase 5 was rewritten rather than amended:

- **A listing has slots, and the skill cannot see them.** Which one a given app exposes lives in App
  Store Connect. Producing only the size you happened to capture is a coin flip, and the phase had
  no answer for losing it — the previous text called resizing a fallback "only for images that
  cannot be re-captured", which reads as *this will not happen to you*.
- **Re-capturing was not available.** Xcode 27 ships iPhone 17-series and Air only; nothing with a
  native 6.5" resolution exists to boot. The escape hatch the old phase assumed was gone.
- **The entry above had told me the size was obsolete**, so deleting the resize step felt like
  removing dead weight rather than removing the only path to a second slot. A scar that overstates
  its lesson causes the next incident.

The fix is a **derivation**, not a resize: scale to the target width, crop the ≤12px of height that
overshoots. Aspect is preserved exactly, no `-z`, source untouched, output in a per-slot directory.
Measured on the real files — 1320 → 1284 gives 2790, so 6 pixels come off the top and 6 off the
bottom of a 2868px image. `-z 2778 1284` on the same source stretches the entire frame by 0.42%.

**Deriving is now the default for iPhone, not a fallback**, because covering every slot costs one
`sips` pair per size and losing the coin flip costs a rejected upload and a round trip.

**Proven 2026-08-11:** the iPhone derivation — five frames scaled 1320→1284 and cropped to
1284 × 2778, dimensions re-read per file, sources intact at 1320 × 2868, no content clipped.

**Undated, therefore unproven:** every driven-flow path (iOS UITest, Android suite, Playwright), the
Android one-shot (no device attached at the time), the locale relaunch, and the **6.1" row** of
Phase 5's table — only the 6.5" derivation has been run against a real listing.
