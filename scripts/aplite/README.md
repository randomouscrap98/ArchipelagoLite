# aplite test and helper scripts

Run from the repo root; see [aplite architecture](../../records/research/20261102_aplite-architecture.md) for when to run which test.

## Tests
- `smoke.py` — every client opens and quits, launcher hand-off, Text Client connect/hint (~20s; after any change)
- `run_paths.py` — every way `aplite.__main__.run()` can end (return, sys.exit codes, crash; come_back or not), in-process with stubs (run by smoke.py)
- `pyright-aplite.json` — pyright on aplite/ with only possibly-unbound/undefined-name rules (pinned 1.1.392 via uvx; run by smoke.py)
- `manual_check.py` — Manual Client end to end: two-Manual seed, local server, prompt, tree send, UT goal block, /send, /connect re-asks, auto-reconnect asks nothing (~1.5 min; needs two manuals installed)
- `multislot_check.py` — multi-slot client end to end: 3-slot ChecksFinder fixture (ignore/multislot), local server, connect, merged/per-slot logs, chat, ItemSend dedup, item filter, hints, wrong slot, room mismatch, save/load, room password dialog (multi + normal client) (~60s; after multislot or password changes)
- `behavior.py` — headless Textual pilot checks of UI behavior (incl. docs reader + real docs link check) (~50s; after UI changes)
- `checks.py` — deep editor checks against every installed game (after editor changes, upstream merges, Textual bumps)
- `keys_check.py` — headless keyboard-rule checks for the editors
- `client_fixes_check.py` — aplite/client_fixes.py against the real custom apworlds with fake contexts
- `fixes_update_check.py` — client-fix update loading/version checks (no network, temp folder)
- `bgtest.py` — keep-in-background end to end on Linux (starts its own manager)
- `harness.py` — shared result table + protected_state() backup/restore for smoke and checks
- `tui-test.sh` — drive a client against a local test server, parking custom apworlds

## Tools
- `setup-env.sh` — container setup after a reset (uv, container venv)
- `ptydrive.py` — drive a TUI in a pty and dump screens (pyte)
- `svg2png.py` — render Textual SVG screenshots to PNG (resvg-py + matplotlib's font; screenshots go in ignore/screenshots)
- `timing.py` — measure launcher / direct-launch startup times
- `worldcheck.py` — per-world load times, failures, launcher components
- `apworld_manager_check.py` — APWorld Manager rows/details/picker against the live index (network, installs stubbed); after manager changes
- `glyphscan.py` — list unsafe glyphs on screen across apps (SVGs to ignore/glyph-preview); run by checks.py `glyphs` in simple mode
- `psfcov.py` — glyph coverage of PSF console fonts
- `monokai.py` — print Textual's ANSI palettes with client color uses
- `pickergrid.py` — print the Client Colors picker grid in truecolor
