# Todo

Open work only. Completed work is in [history.md](history.md); design and reference material is in
[research](research/), and parked/rejected ideas are in [discussions](discussions/).

## Loose ends

- Pack pure-Python site-packages into one zip (~9.7k -> ~5k files in the Windows zip). Risky: `.pyd` packages,
  `certifi.where()` and other data-file users, `.opt-1.pyc` naming in zips. User 2026-11-15: avoid for now.
- Client fixes: the crash notice in a real client is still untried. "Check" in the menu works (2026-11-16).
- Once lite.14 is no longer supported (not at the lite.15 release): drop the "Metroid: Samus Returns" and "A Space
  Archipelago" fixes from `aplite/fixes/fixes.py`. lite.15 does both itself (`LogBuffer` at INFO; `components.py`
  `Override(returns=True)`) and they are harmless repeats there, but main's `fixes.py` is downloaded by every aplite
  version, so removing them early would take them away from lite.14 users who update fixes. The same reasoning kept
  them past lite.15. SAP still untried with the real game.
- Watch for another "new launcher entry missing after a tar/zip update" report (2026-11-18, lite.14 Manage Client
  Fixes): a stale lite.13 components `.opt-1.pyc` survived the extract-over, and `build_dist.sh` compiles with
  `--invalidation-mode unchecked-hash`, so Python ran it despite the new `.py`. Reinstall fixed it. If it recurs:
  measure checked-hash (or timestamp) startup cost for `app/`, and/or add "extract to a fresh folder" to the update
  docs.
- APWorld Manager core-world fixes (2026-11-20, committed on b.15 as `3aa01bfd`): untried in a real install + restart.
  If a "core world still says Update" report comes back, ask which world and whether they restarted
  ([APWorld Manager](research/20261106_apworld-manager.md)).
- Watch for another "UT broke after update, deleting host.yaml fixed it" report; compare with
  [UT KeyError after update](research/20261110_ut-keyerror-host-yaml.md) and get their host.yaml first.
- Maybe later: nicer UT `/get_logical_path` output (region breadcrumb; user chose the small patch for now).
- Windows VM, optional: Defender-off timing (user toggles real-time protection; blocked for the agent). A fresh dist
  with custom worlds is on the VM desktop for the user. Measurements:
  [Windows startup measurements](research/20261107_windows-startup-measurements.md).
- Test the `archipelago://` multi-client picker (never exercised).
- Keep in background ([Keep in background](research/20261107_keep-in-background.md)), committed (`8dd4a399`): more host
  testing (desktop shortcuts, AppImage/tar.gz). Not tried: several opens at the same instant. macOS left out (user,
  2026-11-08). Maybe later: manager watcher that exits when install files change (extract-over updates).
- Windows `aplite.exe` (done 2026-11-08, `aplite/launcher_win.c`): tested over SSH on the VM (`--version`, exit
  codes, quoted args, other cwd; own-console error wait) and by VNC double-click (launcher in conhost, Text Client,
  Ctrl+L back, Ctrl+Q closes). Not yet: the `wt` relaunch (no Windows Terminal on the LTSC VM); the user tests the
  full zip (lite.10-13-g74f40ffd) in the VM's `Desktop\ArchipelagoLite-new` (old `Desktop\ArchipelagoLite` left as is).
- Generate Seed with a meta file: Generate run end to end with the GUI's args (`--skip_output`); confirm with the
  reporter.
- Generate modal (2026-11-09, headless only): check Copy log pastes in a real terminal (Windows Terminal) and the
  game table on a real generation.
- Crash safety net only covers `come_back` runs; direct launches still re-raise. The user finds the design a bit
  flimsy (2026-11-08); revisit if more crash reports come in.
- Self-host main screen: with the console input focused, Ctrl+E (Settings) and Ctrl+W (Wake) are taken by the Input
  (end of line / delete word); measured in `behavior.py` (info line). Buttons still work. Found 2026-11-07.

## Ideas to decide

- Options Creator: switching games with unsaved edits to the previous game then saving B drops A's edits from the
  file (they survive in memory until switching back or closing; no dirty guard on the game list). Offered
  2026-12-27, not decided: save-time notice in `save_file()` before `edited.clear()` when `edited` holds other
  games; must not be in `write()` (`player_export()` leaves the player dirty). Details:
  [previous game's section](reports/20261227_options-save-previous-game-sections.md).
- Options Creator: arrowing onto a weighted player's tab pops its game picker (Esc returns to the tabs).
  Alternative: ask only on Enter / Ctrl+N/B. User 2026-11-07: fine as is until tried by hand.
- Ship the built-in apworlds' compiled code in the dist (prebuilt `apworld-code.bin` entries, keyed by content
  instead of path): first start after install/update ~8.6s -> ~6s (estimate) on the Windows VM; no effect on other
  starts. User: later (2026-11-07).
- Startup log: widen "slowest" from 5 worlds to ~15 so slow-start reports find more sadx/osu-style hotspots (offered
  2026-11-07, not decided).
- Spoiler browser (user 2026-11-15, "maybe"): view/search a seed's spoiler in the TUI. The spoiler is already in the
  output zip as `AP_<seed>_Spoiler.txt` (`host.yaml` spoiler: 3), the same file the site serves after upload.
- Fork launcher (set aside for keep-in-background, 2026-11-07): worlds load once, a forked child per component,
  Reload action, Linux only. Design and risks: [Fork launcher](discussions/20261107_fork-launcher.md).

## Self-host follow-ups

- Test on the host: cert/key wss, real players over the internet, reverse proxy (nginx: web + game port with
  `game_bind 127.0.0.1`), AppImage (read-only), Windows (`DETACHED_PROCESS` start, terminate stop).
- Maybe: headless docs for a VPS/systemd (`python -m aplite.selfhost.server serve`, `PYTHONPATH=repo`,
  `SKIP_REQUIREMENTS_UPDATE=1`).
- Import old Host saves (user report 2026-11-05; user: later, not now): old Host saves `<zip>.apsave` next to the zip
  (zlib pickle, `MultiServer.py:682-704`); self-host keeps the save in `Room.multisave` (plain pickle,
  `customserver.py` 152-168; trackers read it). Plan: one-time import in `server.load` when `<source>.apsave` exists
  (check it matches the game), plus "Import save" in Games for already-loaded inactive games. One-way: say so.
  Rejected: sharing the `.apsave` live (patches upstream, two copies, clobbering).

## Release testing

- Smoke `picker` (typed path is picked) failed once on a slow run (34s vs 19s), then passed twice (2026-11-21):
  watch for a timing flake.
- Smoke coverage for Generate Seed (was Generate GUI; add YAML, red row, generate ChecksFinder, modal) and Host on
  Archipelago (against a local fake `/uploads`, like the 2026-11-03 manual test).
- `release.sh` dry run: throwaway clone + local bare repo as origin; check tag numbering, dirty-tree /
  already-tagged refusals, push; stub the build step.
- Linux dist check for the user's host: make smoke's launch command configurable (hard-wired `./aplite.sh`); add
  `dist-check.sh` (build_dist, AppImage `--version` / `--list`, smoke against the AppImage). Run per release.
- Windows zip: write a manual checklist for one real-Windows run (python path, `aplite.exe` relaunch loop 75, WT
  detection).

## Client Colors follow-ups

- Windows: check the ColorPicker's 256/16-color note on conhost (Rich says truecolor only if VT mode was on at console
  creation; unverified) and WT.

## Command palette (Ctrl+P "Options") consistency

User 2026-11-05, low priority. It is Textual's CommandPalette and does not match aplite: modal look (input
`border: hkey black 50%`, drawn as half blocks by glyphs; panel/backdrop styling), search keys do not follow R1
([Keyboard rules](research/20261103_keyboard-rules.md)), focus styling differs. App CSS can override its DEFAULT_CSS;
keys may need a subclass or our own options modal.

## Manual Client follow-ups

- Not done: sort settings (fixed: natural, sort-key, articles ignored), `visible_events` in the items tree, item
  classification colors, the template's deathlink button (we have `/death`).
- The reporter's KeyError `'not set'` (an old copy won the version race) is moot now: none of the copies run.

## Multi-slot Text Client follow-ups

v1 released in lite.15 (2026-11-21). Built per the 2026-11-21 UX decisions (history.md); code map in
[aplite architecture](research/20261102_aplite-architecture.md) (`multislot.py`), test
`scripts/aplite/multislot_check.py`. Research: [Multi-slot protocol](research/20261107_multi-slot-protocol.md).

- User to try live, then decide: launcher name (built as "Text Client (Multi-Slot)" so "text cl" still finds Text
  Client first; the alternative is ranking prefix matches first in the launcher), slot row content, tag colors, keys
  (Ctrl+Y add, Ctrl+R close, Ctrl+G slots pane, Ctrl+O/S, Ctrl+T address), "All" tab vs "All slots" row naming.
- Not tested yet: a real archipelago.gg room (wss, port change -> "Different room"), 5+ slots, long sessions (log
  memory: every line of every slot is kept), the bell in a real terminal, Windows.
- Known limits: closing a slot drops its unmerged lines; a slot's `/connect` command points just that slot elsewhere.
  A saved wrong password costs one extra login try before the dialog says "Wrong password" (first ask on a
  connection isn't marked wrong).
- Password dialog (all clients): screenshots in
  [multislot screenshots](research/20261121_multislot-screenshots/); not tried with real clients that override
  `server_auth` without calling the base (they keep their own prompt).
- Not in v1: offline-items popup, copy-hint template, per-slot address override.

### UT tracker per slot

Built 2026-12-12 ([Multi-slot tracker](reports/20261212_multislot-tracker.md); spike:
[UT multi-core spike](reports/20261212_ut-multi-core-spike.md)). Open:

- Released in lite.16; the user tested it locally with the Hints In Logic column (2026-12-13). Still untried:
  archipelago.gg rooms and Windows.
- Per-session YAML folder / "Add from YAML/folder" (today UT's `player_files_path` setting is used; an invalid YAML there
  makes every YAML'd slot show UT's generation error).
- Maybe: run UT generation/recalculation on one dedicated thread so the UI doesn't freeze (user 2026-12-12: not now;
  risky: `sys.argv`, global world state; see [Tracker generating message](reports/20261212_tracker-generating-message.md)).
  Today a "Generating the tracker..." line shows meanwhile. Measure a slow world (Pokemon Emerald) first.
- Not tested: same-game YAML-less slots with equal slot data, worlds far slower than Satisfactory (generation is
  synchronous on the event loop), YAML names not matching slot names.

## Ideas (optional)

- Main menu sort option (user 2026-11-07): some people have a lot of clients.
- Research (not started): which list items across aplite activate on single click vs double click; count each.
  User 2026-11-07.
- Copy text in clients (user request 2026-11-13): log tabs now support selection/copy; options and 5 open decisions
  are in [Copying text](research/20261113_copy-text.md) and [Copy text scope](discussions/20261113_copy-text-scope.md).
- Client input autocomplete: maybe region names for UT `/get_logical_path` (needs UT's world; user 2026-11-20: not
  yet).
- Per-game extras in the client TUI (EnergyLink, melee trophy counter, sc2 tracker...).
- Options Creator polish: presets (`world.web.options_presets`), several players per YAML.
- Maybe a different Windows distribution ([Windows distribution research](research/20261102_windows-distribution.md)).
- UT map tab: maybe later, only if the terminal supports images (kitty/sixel detection). User 2026-11-04.
- Upstream the core hooks as a generic "alternate UI" PR.
- DEFERRED (user: not worth it if messy): selective world loading for direct launch (core change to
  `worlds/__init__`; BizHawk/SNI need all handler worlds). Est. ~2.8s -> ~1s for single-game clients (guess).

## Documentation

- User 2026-11-07, not started: write a README for aplite, maybe several docs pages, without making upstream merges
  harder (e.g. leave upstream's `README.md` alone and put ours in new files, like `aplite/README.md` or
  `docs/aplite/`). Pick the layout first. `docs/aplite/README.md` and the in-app Documentation reader now exist; more
  pages are still open.

## Reminders for the user

- Delete the merged local branches b.2-b.14 (all merged into main as of 2026-11-15; the agent does not touch git).
- UT tracker scroll/highlight anchoring (`aplite/tracker.py`): only tested headless; confirm with the reporter.
- lite.16 released (tagged `v0.6.8-lite.16` at `608bbe77`, 2026-12-13). Later work goes to lite.17. Least-tested in
  lite.16: multi-slot UT on archipelago.gg and Windows, Generate Ctrl+A on Windows. Least-tested in
  lite.15: the multi-slot client on a real archipelago.gg room (wss, port change -> "Different room", 5+ slots, long
  sessions), the password dialog with real clients, the self-host stray-port reset on the user's server (restart
  should move room 2802c3f6 back to 38281). Least-tested in lite.14 (`756ab1d5`): Banjo-Tooie with the real game
  (`tab_items` fix, patch/autostart on start). Least-tested in lite.13: a real self-host start/stop with the spinner,
  Generate's spinner on a long generation. From lite.12: flat zip extracted over a real Archipelago folder, Copy log
  (OSC 52) in WT, docs reader on real terminals, the AppImage (built on the host only). From lite.11: Manual
  `.apmanual` files, scouting, `/death`, uninstalled Manuals; `aplite.exe` double-click into Windows Terminal; spares
  + Windows updates. Confirm with reporters: Manual (the "not set" reporter), osu! network crash, ANSI Client Colors
  freeze (lite.10).
- Client fixes (now `aplite/fixes/fixes.py`; lite.7 notes): try Warioworld / DKC / Luigi's Mansion with the real games;
  decide whether to post the upstream report drafts ([World GUI tabs](research/20261105_world-gui-tabs.md)). Later
  idea: SMS / LM / Warioworld info tabs read from ctx (same note).
- Self-host behind nginx on a sub-path: config + nginx snippet in
  [Self-host proxy](research/20261104_selfhost-proxy.md) (no `X-Forwarded-Prefix` header needed: the prefix comes
  from `public_url`).
- AppImage terminal relaunch: confirmed working on the user's terminal (2026-11-04); other terminals' argument syntax
  only tested with fakes (ptyxis/kgx `--`, konsole/alacritty/xterm `-e`, xfce4/mate/terminator `-x`).
- lite.6 notes: [v0.6.8-lite.6](reports/20261104_v0.6.8-lite.5-6.md) (tagged at `ea7c84a7`). Confirm with the reporters:
  Text Client messages/slot prompt, Ctrl+Q at prompts, SNI (fix `sni_path`: `<steam-deck-home>`). Still open from lite.4:
  ask the users who reported the hangup spin how they launched it.
- To test on real Windows (Wine's console garbles Textual; the build itself started fine under Wine). b.4 additions:
  Ctrl+Space path completion in conhost / WT (may not arrive as ctrl+space or NUL), Generate GUI's piped Generate
  child + ROM prompt relay, Host on Archipelago browser opening.
- Test the tar.gz data folder on the host: fresh extract, drop-in over an official tar.gz folder (shared host.yaml,
  custom_worlds), and an old-layout Lite tar.gz (data in `app/`) getting moved + the modal. Same on real Windows
  (zip).
- Unverified on the host: AppImage/tar.gz (`aplite/build_dist.sh`; glibc python + FUSE can't run in the container),
  Windows zip (needs a real Windows box: `aplite.cmd` -> wt relaunch, relaunch loop exit code 75, TUI in WT/conhost),
  xdg-open browser opening (Web Options), LttP/OoT Adjuster windows.
- Glyphs: verify fancy/simple + auto-detect on real Windows (conhost, WT); "…" (our strings, Textual ellipsis) left
  as is: missing only in Arch's default tty font.

## Per-app help (idea, 2026-11-09)

Ctrl+P "Documentation"/help deliberately left out of the reader: users would expect it to open help for the current
app, so decide per-app help pages first.

## Docs FAQ (later, 2026-11-09)

Eventual FAQ page in `docs/aplite/` (link from README; the in-app reader follows it). Topics so far:

- Greyed-out launcher entries: need the official desktop (kivy) GUI, not bugs.
- Garbled lines/boxes: Ctrl+P glyphs -> simple; on Windows use Windows Terminal, not the old console.
- Self-host, friends can't connect: forward the server port on the router.
- Where the logs are (move from README's help section).

Hold off on per-tool pages, client details, APWorld Manager, dev docs until the system settles.
