# launch — iOS (simulator and device)

Loaded by `dev:launch` (and its doors `dev:shots`, `dev:launch-kill`) once Step 2.2 has detected this platform. Phase 1, Steps 2.0–2.2a, Error Recovery and Rules stay in `SKILL.md` and still apply.

### Step 2.3 — iOS Project Discovery

#### 2.3.0 — Resolve the Xcode toolchain FIRST

```bash
if ! xcrun simctl help >/dev/null 2>&1; then
  for x in /Applications/Xcode*.app; do
    [ -x "$x/Contents/Developer/usr/bin/simctl" ] && export DEVELOPER_DIR="$x/Contents/Developer" && break
  done
fi
xcrun simctl help >/dev/null 2>&1 || echo "No full Xcode found — only Command Line Tools."
```

**2026-08-05 — `xcrun simctl` failed on a machine with Xcode installed.** `xcode-select -p` pointed
at `/Library/Developer/CommandLineTools`, which ships no `simctl`, while
`/Applications/Xcode-27.0.0-Beta.3.app` sat there fully working. Every iOS step below — list, boot,
install, launch — dies with *"unable to find utility simctl"*, and the honest-looking readings of
that are all wrong: "no simulators", "iOS unavailable", "not a Mac with Xcode". It is a **false
negative on a fully-equipped machine**, which is worse than an error.

`DEVELOPER_DIR` is used deliberately instead of `sudo xcode-select -s`: it fixes this run without
sudo and without changing global state the developer did not ask you to change.

#### 2.3.1 — Find the Xcode project file

```bash
# Search root and common iOS subdirectory names
for subdir in "$PROJECT_ROOT" "$PROJECT_ROOT"/iOSApp "$PROJECT_ROOT"/ios "$PROJECT_ROOT"/iosApp; do
  # Prefer .xcworkspace (required for CocoaPods)
  if ls "$subdir"/*.xcworkspace 2>/dev/null | head -1; then
    IOS_DIR="$subdir"
    XCODE_FILE="$(ls "$subdir"/*.xcworkspace 2>/dev/null | head -1)"
    XCODE_FLAG="-workspace"
    break
  elif ls "$subdir"/*.xcodeproj 2>/dev/null | head -1; then
    IOS_DIR="$subdir"
    XCODE_FILE="$(ls "$subdir"/*.xcodeproj 2>/dev/null | head -1)"
    XCODE_FLAG="-project"
    break
  fi
done
```

#### 2.3.2 — Detect scheme and bundle ID

**Path 0 — a scheme NAMED by 2.2a wins outright.** If a shared `.xcscheme`, a `.vscode` entry or an
`.idea/runConfigurations` entry names the scheme to run, use it and skip the heuristics below. That
is the project stating the answer; A and B are two ways of inferring it.

> **2026-08-05 — 2.2a had no consumer here.** The step was made platform-neutral, and then only the
> web path (2.6.2) actually read its output — iOS and Android went on inferring while the
> declarations sat unused. A rule stated generally and consumed narrowly is *worse* than one honestly
> scoped, because it looks fixed. If 2.2a returns nothing for iOS, fall through to A/B and say so.

> **Path 0 is also the fast path, by three orders of magnitude.** Measured the same day on the
> 1130-scheme project: reading the declarations took **~4.2 s**, while `xcodebuild -list` — Path B —
> **never returned**, hitting a 120 s alarm. That is this file's own `xcodebuild -list hangs (SPM
> resolution)` recovery row, reproduced. Preferring the declaration is not only more correct here,
> it is the difference between four seconds and a hang.

**Path A — xcodegen project (project.yml exists):**

Read `project.yml` directly and extract:
- **Scheme**: The first key under `schemes:` that is NOT a test or screenshot scheme
- **Bundle ID**: The `PRODUCT_BUNDLE_IDENTIFIER` value under the target with `type: application`

This is preferred because it is instant — no SPM package resolution.

**Path B — Standard Xcode project (no project.yml):**

```bash
xcodebuild -list $XCODE_FLAG "$XCODE_FILE" 2>/dev/null
```

Pick the app scheme, **declaration first**:

1. **`productType` from the pbxproj.** Build `target → productType` from every `project.pbxproj` under
   the root (excluding `Pods/`, `Carthage/`, `.build/`, `DerivedData/`), resolve each scheme to its
   target — the `BlueprintName` in a shared `.xcscheme` if there is one, else the scheme's own name,
   which is what Xcode's autocreated schemes use — and keep only targets declaring **exactly**
   `com.apple.product-type.application`. Exactly, because `com.apple.product-type.application.watchapp2`
   starts with the same string and is not the app to launch on an iPhone.
2. **The name blocklist, only if step 1 read nothing** — an absent or unparseable pbxproj, or a scheme
   whose target is not found. Exclude names ending with `Tests`, `UITests`, or containing `Widget`,
   `Screenshot`, `Watch`, `Extension`, `Clip`. Prefer the scheme matching the project/workspace filename.

The blocklist stays, because it is the only thing that can drop a `Tests` scheme — a Tests scheme
builds the app target, so the declaration calls it an application. But it must not go FIRST: it
matches names that say what a target **is**, and most extensions are named for what they **do**.
`SonicPlayerShare` matches nothing in it, so a project with one share extension counted two app
schemes and refused to run at all.

> **`xcodebuild -showBuildSettings` is deliberately not in this ladder**, despite being the most direct
> read. Measured at **1.9 s per scheme**, and it prints the settings of *every* target the scheme
> builds — for `SonicPlayerShare` it emitted `PRODUCT_TYPE = app-extension` *and* `PRODUCT_TYPE =
> application`, because the scheme builds the host app too. A `grep | head -1` against that output is a
> coin toss. Against the 1130-scheme project below it is also over half an hour.

**Exclude dependency schemes first** (`Pods/`, `Carthage/`, `.build/`, `DerivedData/`) — CocoaPods
and SPM generate one per dependency and none of them is the app.

**If 2–10 schemes survive, present them and ASK. Above that, do NOT list — say the count and require
either 2.2a's declaration or an explicit scheme argument.**

> **2026-08-05, measured.** A real project carried **1130** shared schemes, and the exclusion filter
> (`Tests`, `UITests`, `Widget`, `Screenshot`, `Watch`, `Extension`, `Clip`) left **870** survivors.
> At that scale the heuristic is not weak, it is meaningless — and so is "present them and ask",
> because 870 options is not a question anyone can answer. My own first count of this repo said
> "21": that was a `-maxdepth 4` artifact, and the truncated number made the problem look survivable.
> **A capped search that reports its capped result as the total is the same false-negative shape as
> the rest of Step 2.0.** Only a declaration resolves this one.

**If `xcodebuild -list` returns few or no schemes, say "no SHARED schemes" — never "no schemes."**
Unshared schemes live in `xcuserdata/`, which is user-local and usually gitignored, so a fresh clone
legitimately shows none while the project has plenty. Two of three repos checked that day reported
zero for exactly that reason. The two statements are different facts and only one is about the
project (Step 2.0, rule 2).

Then extract bundle ID:

```bash
xcodebuild -showBuildSettings \
  $XCODE_FLAG "$XCODE_FILE" \
  -scheme "$SCHEME" \
  2>/dev/null | grep "PRODUCT_BUNDLE_IDENTIFIER" | head -1 | awk '{print $NF}'
```

Store: `$SCHEME`, `$BUNDLE_ID`, `$XCODE_FILE`, `$XCODE_FLAG`, `$IOS_DIR`

### 3A — iOS Simulator

#### 3A.0 — Prefer the bundled script over hand-assembling 3A.1–3A.4

```bash
"$(dirname "$0")/scripts/run-ios.sh" --root "$PROJECT_ROOT"     # from this skill's directory
```

Run it and skip to **Phase 4**. It performs 3A.1 through 3A.4 and prints the Phase 3 summary
itself. Fall through to the steps below only when it exits **2** for a reason it names — more than
one app scheme (pass `--scheme`), or no shared scheme at all — or when the project ships its own
run script, which outranks this one exactly as **2.6.2** says for web.

**Why this is a script and not four prose steps.** The four commands have to agree on one device,
and every way they fall out of agreement is a **false success rather than an error**:

| Hand-assembled | What actually happens |
|---|---|
| `-destination 'name=iPhone 17 Pro'` | ambiguous whenever two runtimes carry that name — it picks, silently |
| `simctl install booted` | ambiguous whenever two devices are booted — it picks, silently |
| `xcodebuild ... \| tail -5 && simctl install` | the pipeline returns `tail`'s status, so a FAILED build installs the previous `.app` |
| `find DerivedData ... \| head -1` | a stale sibling from an old worktree is indistinguishable from what was just built |

> **2026-08-08 — measured on a machine with two iOS SDKs.** `simctl list` showed **two** available
> devices named `iPhone 17 Pro` (iOS 26.5 and 27.0) and **both were booted**. So `name=` and
> `booted` each had two valid answers and neither command complained. Build against one, read the
> screen of the other, and the app looks like it ignored the change — which is the same
> false-negative shape as **Step 2.0**, one phase later. This is not an exotic setup; it is what
> every machine looks like mid-SDK-upgrade.

The script resolves **one** UDID and passes it to every step. It detects rather than assumes:
scheme from `xcodebuild -list -json`, product newest-by-mtime under DerivedData, bundle ID from
that product's own `Info.plist`, and it applies **2.3.0**'s `DEVELOPER_DIR` fix itself. A booted
device outranks a newer shutdown one, because booting a third simulator leaves the developer with
three. `--shot` writes a screenshot, which is the way to see anything when an Xcode install is
missing `Contents/Developer/Applications/Simulator.app` and the runtime boots headless.

`run-ios.sh --help` prints all of it. The steps below remain the reference for what it does, and
the fallback for the cases it declines to guess at.

#### 3A.1 — Select and boot simulator

```bash
xcrun simctl list devices available
```

**One matcher, four rungs.** Whatever the user typed — a class, a name, a UDID — goes through the
same ladder, everything compared lowered. Stop at the first rung that matches anything:

1. UDID, exact.
2. Name, exact.
3. Name, prefix.
4. Name, substring.

`iphone` and `ipad` need no branch of their own — they are rung 4 against a whole family. `ipad air`
is rung 4 against two devices; `iPhone 17 Pro` is rung 2 against one per runtime. No argument means
`iphone` fed through the same ladder: same behaviour as before, one code path.

Rank whatever that rung returned and take the max:

```
(booted, runtime_version, tier, inches, name)
```

- **booted first** — booting a third simulator to run on it is slower and leaves the developer with three.
- **tier** — `Pro Max` 3 › `Pro` 2 › `Air` 1 › rest 0, computed on the name with any `(…)` stripped:
  the chip in parentheses lies about the tier, and `iPad mini (A17 Pro)` is not a Pro.
- **inches** — the integer in `13-inch` / `11-inch`, else 0. Only iPads carry one; it breaks the Pro
  tie, larger wins — matching the existing Pro Max preference for phones.

**If nothing matches, list the available names.** An absence is a claim and needs its search path
(Step 2.0, rule 2). A whole-name case-SENSITIVE compare once answered "no such device" to `ipad` on
a machine holding twelve of them — the absence was really a spelling.

```bash
xcrun simctl boot "$SIM_NAME" 2>/dev/null || true
open -a Simulator
```

#### 3A.2 — Build

```bash
cd "$IOS_DIR"
xcodebuild build \
  $XCODE_FLAG "$XCODE_FILE" \
  -scheme "$SCHEME" \
  -destination "platform=iOS Simulator,name=$SIM_NAME" \
  -configuration Debug \
  -skipMacroValidation
```

**On build failure:** Show errors and STOP. Do not proceed to install.

#### 3A.3 — Find the built .app

```bash
APP_PATH=$(find ~/Library/Developer/Xcode/DerivedData -path "*/$SCHEME-*/Build/Products/Debug-iphonesimulator/*.app" -maxdepth 6 -type d 2>/dev/null | head -1)
```

#### 3A.4 — Install and launch

```bash
xcrun simctl install booted "$APP_PATH"
xcrun simctl launch booted "$BUNDLE_ID"
```

---

### 3B — iOS Physical Device

#### 3B.1 — List and select device

**Always list all devices first** so the user can see what's available:

```bash
xcrun devicectl list devices 2>&1
```

Display the results as a formatted table showing Name, State (connected/unavailable), and Model. Then:

- If `iphone` / `ipad` was given, filter the listing by name to that family FIRST — the class token
  means the same thing here as in **3A.1**. Without this it would silently mean nothing when combined
  with `device`, and a token that lies is worse than one that is absent
- If a specific device name was provided in arguments, match it
- Otherwise, **automatically pick the first device with State = `connected`** — no need to ask
- If NO devices are connected: "No physical iOS device connected. Connect a device and try again, or use `/dev:launch ios sim`."

**Use the `Identifier` column from `devicectl list devices`** (UUID format) — NOT the UDID from `xctrace`.

#### 3B.2 — Build for device

```bash
cd "$IOS_DIR"
xcodebuild build \
  $XCODE_FLAG "$XCODE_FILE" \
  -scheme "$SCHEME" \
  -destination "generic/platform=iOS" \
  -configuration Debug \
  -skipMacroValidation
```

#### 3B.3 — Find the built .app

```bash
APP_PATH=$(find ~/Library/Developer/Xcode/DerivedData -path "*/$SCHEME-*/Build/Products/Debug-iphoneos/*.app" -maxdepth 6 -type d 2>/dev/null | head -1)
```

#### 3B.4 — Install and launch

```bash
xcrun devicectl device install app --device "$UDID" "$APP_PATH"
xcrun devicectl device process launch --device "$UDID" "$BUNDLE_ID"
```

---
