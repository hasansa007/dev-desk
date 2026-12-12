# launch — Web (prototype and framework app)

Loaded by `dev:launch` (and its doors `dev:shots`, `dev:launch-kill`) once Step 2.2 has detected this platform. Phase 1, Steps 2.0–2.2a, Error Recovery and Rules stay in `SKILL.md` and still apply.

### Step 2.5 — Web Project Discovery

Run only when platform is web.

#### 2.5.1 — Choose serve directory

Default to the current working directory (`$PWD`). This is what the user expects when they say "open page" or "run the html" from a folder containing the file.

#### 2.5.2 — Detect HTML entry file

If the user passed an explicit filename argument, use it. Otherwise:

```bash
# Prefer common entry names, then fall back to any .html in the directory
for candidate in index.html main.html app.html; do
  [ -f "$SERVE_DIR/$candidate" ] && ENTRY="$candidate" && break
done
if [ -z "$ENTRY" ]; then
  # Take the only .html if there's exactly one; otherwise list and ask
  HTML_COUNT=$(ls "$SERVE_DIR"/*.html 2>/dev/null | wc -l | tr -d ' ')
  if [ "$HTML_COUNT" = "1" ]; then
    ENTRY=$(basename "$(ls "$SERVE_DIR"/*.html)")
  elif [ "$HTML_COUNT" -gt 1 ]; then
    ls "$SERVE_DIR"/*.html
  fi
fi
```

If multiple `.html` files exist and no entry was specified, present the list and ask which to open. Do not guess.

#### 2.5.3 — Pick a port

If the user passed a numeric port, use it. Otherwise pick the first free port starting at 8000:

```bash
PORT=8000
while lsof -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; do
  PORT=$((PORT + 1))
  [ "$PORT" -gt 8999 ] && echo "No free port in 8000–8999" && exit 1
done
```

Store: `$SERVE_DIR`, `$ENTRY`, `$PORT`

### Step 2.6 — Framework App Discovery

Run only when `HAS_WEBAPP`.

#### 2.6.1 — Find the app directory and its dev script

```bash
APP_JSON=$(find "$PROJECT_ROOT" -maxdepth 2 -name package.json -not -path "*/node_modules/*" -not -path "*/.*" \
  -exec grep -l '"dev"' {} \; 2>/dev/null | head -1)
APP_DIR=$(dirname "$APP_JSON")
DEV_SCRIPT=$(node -p "require('$APP_JSON').scripts.dev" 2>/dev/null)
echo "$APP_DIR — dev: $DEV_SCRIPT"
```

#### 2.6.2 — Find the LAUNCH PATH — prefer the project's own script

**Do not reach for `npm run dev` first.** Many repos wrap it in a script that does work the bare
command skips — starting a local database, injecting env, linking a deploy CLI, freeing the port.
Running the bare command instead boots a *differently configured* app that looks fine and behaves
subtly wrong. Check in this order and use the first that exists:

| Order | Source | Look for |
|---|---|---|
| 1 | **The project's DECLARED entry points** | read at **2.2a** — all platforms, not just this one |
| 2 | **A project launch script** | `.vscode/dev.sh`, `bin/dev`, `scripts/dev*`, `dev.sh`, a `dev`/`start` target in `Makefile`/`Justfile` |
| 3 | **A documented command** | `CLAUDE.md`, `README.md`, `CONTRIBUTING.md` — a "run locally" / "development" section |
| 4 | **The package.json script** | `<pm> run dev`, package manager from the lockfile: `package-lock.json`→npm · `pnpm-lock.yaml`→pnpm · `yarn.lock`→yarn · `bun.lockb`→bun |

**Read the script before running it** — it tells you the port, the prerequisites (Docker, a local
database), and whether it opens a browser itself. If it already opens one, do not open a second.

#### 2.6.2a — Declared entry points

Moved to **Step 2.2a**, which runs for every platform. It is not a web step: the same rule
covers `.xcscheme` files and `.idea/runConfigurations`. Do not re-implement it here.

#### 2.6.3 — Resolve the port

From the dev script's own flags first (`-p 3007`, `--port 5173`, `${PORT:-3007}`), then the
launch script, then framework defaults: Next 3000 · Vite 5173 · CRA/Remix 3000 · Astro 4321 ·
SvelteKit 5173. **Never assume — a wrong port makes a healthy server look dead.**

Store: `$APP_DIR`, `$LAUNCH_CMD`, `$PORT`, `$OPENS_BROWSER`

---

### 3E — Web Prototype (local HTTP server)

Use when an HTML file needs to be served (rather than opened with `file://`). Required
whenever the page loads other local files via `<script src="…">`, fetch, modules,
JSX/Babel-in-browser, etc., because browsers block those under `file://`.

#### 3E.1 — Reuse an existing server if possible

```bash
if lsof -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
  # If something is already serving the same dir on this port, just reuse it
  curl -s -o /dev/null -w "%{http_code}" "http://localhost:$PORT/$ENTRY"
fi
```

If port is in use by an unrelated process, pick the next free port (see 2.5.3).

#### 3E.2 — Start the server in the background

Prefer `python3 -m http.server` (always present on macOS). Fall back to `npx http-server`
or `php -S` if Python is unavailable.

```bash
cd "$SERVE_DIR"
python3 -m http.server "$PORT" >/tmp/run-web-$PORT.log 2>&1 &
disown
sleep 1
```

#### 3E.3 — Verify the entry loads

```bash
curl -s -o /dev/null -w "HTTP %{http_code}\n" "http://localhost:$PORT/$ENTRY"
```

If the response is not 200, show the server log (`/tmp/run-web-$PORT.log`) and stop.

#### 3E.4 — Open in the browser

```bash
open "http://localhost:$PORT/$ENTRY"   # macOS
# Linux: xdg-open ; Windows: start
```

#### 3E.5 — Tell the user how to stop it

After launching, print:
```
Serving <SERVE_DIR> on http://localhost:<PORT>/<ENTRY>
Stop the server: /dev:launch-kill <PORT>
```

---

### 3F — Framework Web App (Next / Vite / Astro / SvelteKit / CRA …)

Use when `HAS_WEBAPP`. The app needs **its own dev server**; serving the directory statically (3E)
would hand the browser raw source.

#### 3F.1 — Is one already running? CHECK FIRST, ALWAYS

```bash
lsof -nP -iTCP:$PORT -sTCP:LISTEN 2>/dev/null
```

**If something is listening → do NOT start anything. Open the browser and stop.**

```bash
curl -s -o /dev/null -w "HTTP %{http_code}\n" "http://localhost:$PORT"
open "http://localhost:$PORT"     # macOS · Linux: xdg-open · Windows: start
```

Report it as reuse: *"Your server was already up on :3007 — opened it, started nothing."*

This is a **guard, not an optimisation.** Launch scripts commonly free the port before binding —
this repo's does, with `lsof -ti tcp:3007 | xargs kill` on its first line. Running one against a
live server silently kills the developer's process and replaces it with yours. Their server is
theirs: you may open it, never restart it.

If the port answers but the response looks wrong (404 on `/`, a different app), say so and ask
rather than killing it.

#### 3F.2 — Nothing running → start it

Use `$LAUNCH_CMD` from Step 2.6.2 — the project's own script when it has one, the package.json
script otherwise. Run from `$APP_DIR` (or the script's own directory), backgrounded and disowned so
the terminal stays free:

```bash
cd "$APP_DIR"
$LAUNCH_CMD >/tmp/run-webapp-$PORT.log 2>&1 &
disown
```

**Say what you are about to run, before running it** — a launch script can start Docker, boot a
local database, or pull remote env, and that is not a surprise to spring on someone.

#### 3F.3 — Wait for it to actually listen

Dev servers take seconds to bind, and framework startup is not instant. Poll rather than sleeping a
guessed interval:

```bash
for i in $(seq 1 60); do
  nc -z localhost "$PORT" 2>/dev/null && break
  sleep 1
done
nc -z localhost "$PORT" 2>/dev/null || { tail -40 /tmp/run-webapp-$PORT.log; exit 1; }
```

**On timeout, print the log and STOP.** Do not open a browser at a port nothing is serving — a
blank tab is a worse error message than the stack trace sitting in the log.

#### 3F.4 — Open the browser

Skip if `$OPENS_BROWSER` — the project's script already does it, and a second tab is noise.

```bash
open "http://localhost:$PORT"
```

#### 3F.5 — Report, including how to stop it

```
Running <app-name> on http://localhost:<PORT>   (started by this skill)
Log:  /tmp/run-webapp-<PORT>.log
Stop: /dev:launch-kill
```

**Do not print `lsof -ti:<PORT> | xargs kill`.** It kills the listener and nothing else, so every
background process the launch script started — a build worker, a queue consumer — reparents to init
and keeps running. Observed 2026-08-05: three `worker.py` processes leaked this way, one per dev
session, all still polling the same local queue. `/dev:launch-kill` kills the tree from the top so
the script's own traps fire.

**Teardown rule: stop only what you started.** If 3F.1 found the server already up, you started
nothing — say that, and never offer to stop it. If the launch script also started a database or a
container, say what is now running that was not before.

---
