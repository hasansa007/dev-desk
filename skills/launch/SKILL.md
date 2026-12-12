---
name: launch
description: >
  COMPILES and launches a real app: an Xcode or Gradle build onto a simulator, emulator or device
  (scheme, bundle ID, package and activity auto-detected; xcodegen, CocoaPods, SPM, KMP), or a web
  app on its own dev server. A dev server already listening is reused, never restarted; otherwise
  the project's OWN launch script wins over a bare `npm run dev`. Static prototypes are served over
  local HTTP. Trigger on: "run the app", "build and run", "launch on simulator", "run on device",
  "run on emulator", "run on iPhone", "run on Android", "start the dev server", "open the app",
  "serve this", "preview the prototype".
allowed-tools: ["Bash(git status:*)", "Bash(git log:*)", "Bash(git diff:*)", "Bash(git show:*)", "Bash(git rev-parse:*)", "Bash(git branch --show-current)", "Bash(git fetch:*)", "Bash(git worktree list:*)", "Bash(xcodebuild -list:*)", "Bash(xcrun simctl list:*)", "Bash(adb devices:*)", "Bash(lsof:*)", "Bash(python3 ~/.claude/.dev-root/scripts/dev.py:*)"]
---

# Run — Universal Build & Run

Build and run any iOS or Android project. Detect everything dynamically — never hardcode
scheme names, bundle IDs, package names, simulator names, or file paths.

---

## Phase 1 — Parse Arguments

`android` is optional. Parse tokens case-insensitively in any order:

| Token | Meaning | Default |
|---|---|---|
| `ios` / `android` / `web` | Platform | Auto-detect from project files |
| `sim` / `simulator` / `emulator` | Target: simulator/emulator | iOS: simulator; Android: emulator if no device connected |
| `device` / `phone` | Target: physical device. `phone` is an alias of `device` — it is **not** a device class | — |
| `iphone` / `ipad` | iOS device CLASS. Orthogonal to `sim` / `device`: the class says *which family*, those say *simulator or hardware* | `iphone` |
| `debug` / `release` | Build configuration (mobile only) | `debug` |
| Bare integer (e.g. `8080`) | Web server port | First free port in 8000–8999 |
| Anything else in quotes or multi-word | Device/simulator name OR HTML entry filename — matched case-insensitively, substring allowed (**3A.1**) | iOS: latest iPhone sim; Android: first available; Web: auto-detected entry |

Examples:
- `/dev:launch` — auto-detect platform, run on simulator/emulator/browser
- `/dev:launch ios device` — iOS on physical device, debug
- `/dev:launch ios ipad` — iOS on an iPad simulator
- `/dev:launch ios ipad device` — iOS on a connected physical iPad
- `/dev:launch ios "ipad air"` — substring, case-insensitive: matches `iPad Air 13-inch (M4)`
- `/dev:launch android` — Android on emulator, debug
- `/dev:launch ios sim "iPhone 16 Pro"` — iOS on named simulator
- `/dev:launch android release` — Android release build on emulator/device
- `/dev:launch web` — a framework app: reuse its dev server if up, else start it; a static folder: serve it
- `/dev:launch web 8080` — serve on port 8080
- `/dev:launch web index.html` — serve and open a specific entry file

---

## Phase 2 — Project Discovery

### Step 2.0 — Three resolution rules — read before any detector

Every detector below, and every tool that points at this phase, obeys these. They exist because the
same failure happened three times in one day, in three unrelated places.

**1. Installed ≠ reachable. Check all three hiding places before reporting a capability absent.**

| | Where it hides | Miss looks like |
|---|---|---|
| `PATH` | the obvious one | — |
| The SDK's canonical location | `${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools/` | "Android unavailable" |
| The **toolchain selector** | `xcode-select -p` pointing at Command Line Tools while Xcode sits installed | "no simulators" |

**2. Never report absence without printing where you looked.** *"iOS unavailable"* is a claim; it
needs its search path attached. This is the rule with teeth — a false negative survives only while
it is unexamined, and a visibly empty search path is self-refuting. **These failures do not error,
they answer** — and a confident wrong answer gets believed in a way a stack trace never does.

This rule covers the **empty** result only. Its other half — a **non-empty** result that answers a
narrower question than you asked, and so gets reported as the broader one — is
`shared/entry.md` § *A result is not a claim*. Same failure mode, one file, no copy of it here.

**3. Prefer a DECLARATION over a guess.** When the project states a fact, read the statement rather
than inferring it from names:

| Guess | Declaration |
|---|---|
| `dev.sh`, `bin/dev`, `scripts/dev*` | `.vscode/launch.json` · `.xcscheme` · `.idea/runConfigurations` (2.2a) |
| a hardcoded store dimension | the device's native resolution (`dev:shots` Phase 5) |
| `grep '#[0-9]+'` over an epic body | its `- [ ] #N` task list (`dev:board` 4.1) |
| `[ -d "$dir/.git" ]` | `git rev-parse --show-toplevel` (2.1) |

> **2026-08-05 — four instances, one root.** `adb` present but off `PATH`; `simctl` present but not
> selected; a run script found by filename while `launch.json` named it outright; an epic child
> invented by a bare `#N` grep. Each encoded a *correct principle* as a *fragile lookup*, and each
> failed as a **false negative rather than an error**. The `adb` fix was written into one tool while
> this file had carried the same fallback for the emulator 200 lines away — neither knew about the
> other. **That** is why these rules sit here, at the top of the phase every tool points at, instead
> of being re-learned per skill.

### Step 2.1 — Find project root

Walk up from the current working directory to find the project root:

```bash
# Git first — it is the only form that gets WORKTREES right.
dir="$(git rev-parse --show-toplevel 2>/dev/null)"
if [ -z "$dir" ]; then
  dir="$PWD"
  while [ "$dir" != "/" ]; do
    ls "$dir"/*.xcworkspace "$dir"/*.xcodeproj "$dir"/project.yml 2>/dev/null && break
    [ -f "$dir/gradlew" ] && break
    [ -e "$dir/.git" ] && break        # -e, not -d: in a worktree .git is a FILE
    dir="$(dirname "$dir")"
  done
fi
echo "Project root: $dir"
```

**2026-08-05 — `-d "$dir/.git"` resolved `$PROJECT_ROOT` to `/`.** In a git worktree `.git` is a
*file*, not a directory, so the `-d` test never fires and the loop never stops: measured from
a real worktree under `~/.superconductor/worktrees/` it climbed through `~/`, through
`/Users/`, and returned **`/`**. Every detector below then searches the filesystem root — and
`dev:launch-kill`, which reads this section, would have treated *every process on the machine* as
owned by the project. `git rev-parse --show-toplevel` returns the worktree's own path, which is why
it goes first and why the fallback tests `-e`.

Store as `$PROJECT_ROOT`. **It is a boundary, not a hint** — every detector below searches inside it
and nowhere else. Additional working directories, sibling repos and anything else this session
happens to be able to read are NOT this project.

### Step 2.2 — Detect platform(s)

If the user did not specify a platform, detect from project files:

```bash
HAS_IOS=false
HAS_ANDROID=false
HAS_WEBAPP=false
HAS_WEB=false

# iOS markers (check root and common subdirectories)
find "$PROJECT_ROOT" -maxdepth 2 \( -name "*.xcodeproj" -o -name "*.xcworkspace" -o -name "project.yml" \) -not -path "*/.*" 2>/dev/null | head -1 && HAS_IOS=true

# Android markers
[ -f "$PROJECT_ROOT/gradlew" ] && HAS_ANDROID=true

# Framework web APP — a package.json carrying a dev script (root or one level down: web/, app/, frontend/)
find "$PROJECT_ROOT" -maxdepth 2 -name package.json -not -path "*/node_modules/*" -not -path "*/.*" \
  -exec grep -l '"dev"' {} \; 2>/dev/null | head -1 && HAS_WEBAPP=true

# Static web prototype — a loose .html (excluding hidden / node_modules)
find "$PROJECT_ROOT" -maxdepth 2 -name "*.html" -not -path "*/node_modules/*" -not -path "*/.*" 2>/dev/null | head -1 && HAS_WEB=true
```

Platform precedence when multiple are detected:
- Native (iOS/Android) takes precedence over anything web
- **`HAS_WEBAPP` beats `HAS_WEB`.** A framework app needs its dev server (3F); a static file server
  (3E) would serve the source directory and render nothing useful. Repos trip both detectors all the
  time — a Next.js project with a stray `public/preview.html` — and choosing static there is the
  silent-wrong-answer case
- If both iOS and Android exist (KMP/multi-platform): cwd inside `iOSApp/`/`ios/`/`iosApp/` → iOS; inside `androidApp/`/`app/` → Android; otherwise ask
- **If NOTHING is detected in `$PROJECT_ROOT`, say so and STOP.** Two wrong answers live here, and
  the second one is the quiet one:
  - Never fall back to "serve the directory" — an empty static server returns 200 on a directory
    listing and looks like success
  - **Never reach into another repo.** Observed 2026-08-05: `/dev:launch` run from the dev-desk
    repo found no app there and silently continued discovery in ANOTHER repo — a different
    project, reachable only because it was an additional working directory — getting as far as
    reading its launch script before anyone noticed the repo had changed. A session can reach many
    repos; exactly one of them is `$PROJECT_ROOT`. When another obviously holds the app, that is a
    sentence to say, not a licence to launch: *"No app in this repo. `<other-repo>/web` has one
    — launch that instead?"* The user answering "yes" is what makes it the project; proximity is not
  This is not the web path's problem. A repo of skills, a docs repo, a monorepo tool directory —
  any of them can be `$PWD`, and the iOS and Android detectors fail the same way
- If user explicitly passed `web`, use web even when mobile project files are present

### Step 2.2a — Read the project's DECLARED entry points — EVERY platform

Rule 3 of Step 2.0, implemented. Run this for **whatever 2.2 detected** — it is not a web step.
Each ecosystem declares what is runnable in a different file, and the mistake is assuming the
editor you use is the one the project was configured in:

| Platform | The declaration | Notes |
|---|---|---|
| Any | `.vscode/launch.json` · `.vscode/tasks.json` | JSONC — see the parser below |
| iOS | `*.xcodeproj/xcshareddata/xcschemes/*.xcscheme` | the **shared**, committed schemes |
| iOS (xcodegen) | `project.yml` → `schemes:` | already read at 2.3.2 path A |
| Android | `.idea/runConfigurations/*.xml` | Android Studio's equivalent of `launch.json` |
| Android | `settings.gradle*`, `build.gradle*` | already read at 2.4 |

> **2026-08-05 — this step was written web-only and had to be moved.** It first lived under Step 2.6
> (*"Run only when `HAS_WEBAPP`"*), so 2.0's "prefer a declaration over a guess" applied to exactly
> one of three platforms. Re-running it for mobile would not have fixed it either: **not one mobile
> repo checked had a `.vscode/` directory** — mobile is configured in Xcode and Android Studio, so
> its declarations live in `.xcscheme` and `.idea/runConfigurations`. The rule was portable; the
> implementation was shaped like the platform it was discovered on.

**Two iOS-specific traps this exposes:**

- **Unshared schemes are invisible.** Of three mobile repos checked, one had **1130** shared
  `.xcscheme` files and two had **zero** — not because they lack schemes, but because theirs live in
  `xcuserdata/`, which is user-local and usually gitignored. So `xcodebuild -list` can come back
  thin or empty on a fresh clone. **Report that as "no shared schemes", never as "no schemes"** —
  they are different facts and only one of them is the project's.
  *(That count first read "21" here — a `-maxdepth 4` artifact of my own search. Both failure
  directions are live in one bullet: a capped search under-reporting, and gitignored state
  disappearing entirely.)*
- **Enumerating schemes is a declaration; picking one is a guess.** 2.3.2's exclusion list
  (`Tests`, `UITests`, `Widget`, `Screenshot`, …) is a heuristic sitting on top of good data, and it
  degrades as the list grows — with 21 schemes, "the one that isn't a test" is not a unique answer.
  When more than one survives the filter, **present them and ask** (Rules).

```bash
python3 - "$PROJECT_ROOT/.vscode" <<'PY'
import json, re, sys, pathlib
def strip_jsonc(s):                       # comments + trailing commas, STRING-AWARE
    out=[]; i=0; n=len(s); instr=False; esc=False
    while i < n:
        c = s[i]
        if instr:
            out.append(c)
            if esc: esc=False
            elif c=='\\': esc=True
            elif c=='"': instr=False
            i+=1; continue
        if c=='"': instr=True; out.append(c); i+=1; continue
        if c=='/' and i+1<n and s[i+1]=='/':
            while i<n and s[i]!='\n': i+=1
            continue
        if c=='/' and i+1<n and s[i+1]=='*':
            i+=2
            while i+1<n and not (s[i]=='*' and s[i+1]=='/'): i+=1
            i+=2; continue
        out.append(c); i+=1
    return re.sub(r',(\s*[}\]])', r'\1', ''.join(out))
d = pathlib.Path(sys.argv[1])
for f, key, name in (("launch.json","configurations","name"), ("tasks.json","tasks","label")):
    p = d/f
    if not p.exists(): continue
    for e in json.loads(strip_jsonc(p.read_text())).get(key, []):
        cmd = e.get("command") or e.get("program") or e.get("runtimeExecutable") or ""
        print(f"{f}\t{e.get(name,'?')}\t{cmd}")
PY
```

**These files are JSONC, not JSON.** `json.loads` fails outright — comments and trailing commas are
both legal. And a naive `s.replace('//','')` corrupts every `http://` in the file, which is how the
open-in-browser entry gets silently mangled. The strip above is string-aware for exactly that
reason. **If parsing fails, fall through to filename guessing and say so** (Rule 2) — never guess at
the contents of a file you could not read.

Then choose:

- **Pick the entry whose name says run** — `run`, `dev`, `start`, `▶`. If several match they are
  usually *variants*, not duplicates: one injecting remote env, one using a local `.env`.
  **Present them and ask.** Picking silently is how you boot the differently-configured app.
- **Record the stop entries** (`stop`, `⏹`) for `dev:launch-kill`, which otherwise guesses that
  filename too.
- **Never auto-run a destructive entry.** `--wipe`, `reset`, `db reset`, `clean` sit in these files
  beside the run entries — an editor list is a menu, not a queue. Name them; run none.
- **`tasks.json` also declares the build/verify command** (`verify: build`, `check`). Prefer it over
  a guessed `npm run build` wherever a pre-PR build is needed.
- **A declared command can still be WRONG.** Verified 2026-08-05: a repo's default build task
  (`isDefault: true`, i.e. Cmd+Shift+B) ran the app through the remote-env wrapper with **none** of
  the overrides its own launch script applies — pointing localhost at the production database and
  live payment credentials. A declaration tells you what the project *says*; it does not certify it.
  Prefer it over a guess, then still read it.

### Steps 2.3–2.6 — per-platform discovery lives in references

Read ONLY the file for the platform(s) Step 2.2 detected, and run its discovery steps here. Each file
also holds that platform's Phase 3 run path, so it is the one file to keep open from here to launch.
Section numbers are unchanged, so a reference like "3A.1" or "2.6.3" still names the same step.

| Detected | Read | Holds |
|---|---|---|
| iOS | `~/.claude/.dev-root/skills/launch/references/ios.md` | 2.3 discovery · 3A simulator · 3B device |
| Android | `~/.claude/.dev-root/skills/launch/references/android.md` | 2.4 discovery · 3C emulator · 3D device |
| Web (prototype or framework app) | `~/.claude/.dev-root/skills/launch/references/web.md` | 2.5–2.6 discovery · 3E prototype · 3F framework app |

## Phase 3 — Build & Run

### Before executing — Print a summary:

```
## Run: <project-name>
Platform:  iOS / Android
Target:    Simulator (<name>) / Device (<name>)
Config:    Debug / Release
Scheme:    <scheme>           (iOS only)
Bundle ID: <bundle-id>       (iOS only)
Package:   <package-name>    (Android only)
Activity:  <main-activity>   (Android only)
Project:   <path-to-project-file>
```

---

### 3A–3F — run the platform's path from its reference file

The run steps for each platform are in the same file as its discovery (table under Steps 2.3–2.6).

## Error Recovery

| Error | Recovery |
|---|---|
| Build fails with signing errors | Tell user: "Open Xcode, select a team under Signing & Capabilities, then retry." |
| `xcrun simctl install` fails | Ensure simulator is booted: `xcrun simctl boot "$SIM_NAME"` |
| `adb: no devices/emulators found` | Check USB debugging is enabled; for emulator: boot one first |
| `gradlew` permission denied | Run `chmod +x gradlew` |
| `.app` not found in DerivedData | Re-run build without piping output to see full errors |
| `PRODUCT_BUNDLE_IDENTIFIER` contains `$(...)` | Use `xcodebuild -showBuildSettings` which resolves variables |
| `xcodebuild -list` hangs (SPM resolution) | Kill and suggest `xcodegen generate` if `project.yml` exists |
| Web: page renders blank / console shows CORS or "Failed to fetch" for local files | This is exactly why we serve over HTTP — confirm the URL is `http://localhost:<PORT>/<ENTRY>`, not `file://` |
| Web: port already in use | Pick the next free port (Phase 2.5.3) instead of killing the existing process |
| Webapp: port answers but it's a different app | Say so and ASK — never kill a process you did not start |
| Webapp: server never binds within 60s | Print `/tmp/run-webapp-<PORT>.log` and stop; do not open a blank tab |
| Webapp: launch script needs Docker / a local DB | Its prerequisites are the project's, not yours to bypass — surface the script's own error |
| Web: `python3` not installed | Fall back to `npx http-server "$SERVE_DIR" -p "$PORT"` or `php -S localhost:$PORT -t "$SERVE_DIR"` |
| `xcrun: error: unable to find utility "simctl"` | NOT "no Xcode". `xcode-select -p` is on Command Line Tools — set `DEVELOPER_DIR` per **2.3.0**. Every iOS step fails this way, and it reads as "no simulators" |
| `adb: command not found` | NOT "Android unavailable". Try `${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools/adb` — it is routinely installed off `PATH` (Step 2.0, rule 1) |
| `$PROJECT_ROOT` resolves to `/` or to a parent directory | You are in a git **worktree**, where `.git` is a file. Use `git rev-parse --show-toplevel` (**2.1**). Every detector below searches the wrong tree, and `dev:launch-kill` would treat the whole machine as owned |
| `launch.json` / `tasks.json` fails to parse | They are **JSONC** — comments and trailing commas. `json.loads` cannot read them, and stripping `//` corrupts `http://`. Use the string-aware parser in **2.2a**; on failure fall through to filename guessing and SAY SO |
| `xcodebuild -list` shows few or no schemes | Report "no **shared** schemes", not "no schemes" — unshared ones live in gitignored `xcuserdata/` (**2.3.2**) |
| The app on the simulator does not show the change you just built | Two runtimes almost certainly carry the same device name, so `-destination 'name=...'` and `simctl … booted` each picked — silently, and possibly differently. Target by **UDID**, or use `scripts/run-ios.sh` (**3A.0**), which resolves one and reuses it |
| `run-ios.sh` exits 2 with "more than one app scheme" | Now fires only when 2+ targets genuinely declare `com.apple.product-type.application` (**2.3.2**) — extensions and test targets no longer reach it. That case is ambiguous in fact and worth the question. Pass `--scheme NAME`, or fall through to 3A.1–3A.4 |
| `run-android.sh` exits 2 with "no module applies the Android application plugin" | It prints the regex it matched and whether a version catalog was found. A catalog project whose alias is unusual needs `--module :name` |
| `run-android.sh` exits 2 with "more than one Android application module" | It refuses to guess where **2.4.1** would pick the first. Pass `--module :name` |
| The Android app installs but the change is missing | Gradle's `install*` task fans out to every connected device, and `adb install` exits 0 while printing `Failure`. Use **3C.0**, which targets one serial and reads adb's stdout as the status |
| `am start` printed nothing useful and no app appeared | It exits 0 on `Error type 3`. The activity name is wrong — read it from the APK (`aapt2 dump badging`), not from the manifest |

## Rules

- NEVER hardcode scheme names, bundle IDs, package names, simulator names, or file paths
- ALWAYS detect values dynamically from the project files in the current directory tree
- **On iOS, run `scripts/run-ios.sh` (3A.0) rather than hand-assembling 3A.1–3A.4.** The four
  commands must agree on one device, and every way they disagree is a silent wrong answer, not an
  error. Fall through to the prose steps only when the script names a reason it will not guess
- **Target simulators by UDID, never by name, and never `simctl … booted`.** Both are ambiguous
  the moment two runtimes carry the same device name — the normal state mid-SDK-upgrade
- **On Android, run `scripts/run-android.sh` (3C.0) rather than hand-assembling 3C.1–3C.3.** Same
  reason, worse odds: `adb install` and `adb shell am start` both **exit 0 while printing failure**,
  so a hand-assembled chain launches the previous build and calls it success
- **Never `./gradlew :module:installDebug` when more than one device may be attached** — it installs
  to all of them. `assemble`, then `adb -s <serial> install`
- **Read the Android package and activity from the built APK, not from source.** `applicationIdSuffix`
  makes the installed package differ from `applicationId`, and a manifest can declare several
  LAUNCHER activities
- **Find the Android app module by the plugin it applies, resolved through the version catalog** —
  not by the name `:app`, and not by grepping for `com.android.application`, which appears in no
  build file on a catalog project (**2.4.1**)
- Prefer `.xcworkspace` over `.xcodeproj` when both exist (CocoaPods compatibility)
- Prefer parsing `project.yml` over `xcodebuild -list` when available (faster, no SPM resolution)
- Do NOT clean before building unless the user explicitly asks
- Do NOT modify project files, signing settings, or build settings
- Do NOT run `xcodegen generate` automatically — only suggest if build fails with missing-file errors
- If auto-detection finds multiple candidates for any value, present options and ask the user
- On build failure, show error output and STOP — do not proceed to install/launch
- For Android, always `cd` to the directory containing `gradlew` before running Gradle
- **Check the port BEFORE launching a webapp.** If it is already serving, open it and start nothing — launch scripts often free the port first, so running one against a live server kills the developer's process
- **Prefer the project's own launch script over `npm run dev`.** Test for it (`.vscode/dev.sh`, `bin/dev`, `scripts/dev*`, a Makefile target); never hardcode a path, and always fall back to the package.json script. A wrapper usually exists because the bare command produces a differently configured app
- **Stop only what you started**, and say which case it was
- For web, never open an HTML file directly with `file://` if it contains `<script src="...">`, fetch, JSX, or modules — always serve over HTTP
- For web, run the server in the background (`&` + `disown`) so the user keeps their terminal, and tell them how to stop it — **always `/dev:launch-kill`, never a bare port kill**, which orphans whatever the launch script started alongside the server
- After successful launch, print: "App launched successfully on <target>." (mobile) or "Serving on http://localhost:<PORT>/<ENTRY>" (web)

## Phase 4 — Post-launch: "what can I test?"

After a successful **mobile** launch, ALWAYS append a short "What you can test" section to the same response. This helps the user know what surfaces are actually exercised by the build they just got.

Scope it to the **current branch**, not the whole project:

1. Look at `git log --oneline <base>..HEAD` where `<base>` is the merge target (epic branch if on a task branch, else `main`). For each commit on the branch, briefly note what user-visible surface it added or changed.
2. If the branch only contains plumbing (ports, schemas, domain code, build/CI changes), say so explicitly — the user shouldn't hunt for a UI that doesn't exist yet — and list what's testable from the **already-merged** baseline (i.e. the prior phase's surface visible at HEAD).
3. If the project has language / theme / RTL toggles, mention how to flip them when the current branch's changes are language- or layout-sensitive (e.g. iOS simulator language flag, Android emulator settings).
4. Group by feature area, bulleted, no speculation about future tasks. If a surface lands in a later task per the project's plan, mention "lands in Task N" once — don't enumerate the future.

Skip Phase 4 if:
- The build failed (you already stopped per the Rules above).
- The platform was `web` (this section is mobile-app-specific).
- The user explicitly told you to skip post-launch notes (e.g. `/dev:launch quiet`).
