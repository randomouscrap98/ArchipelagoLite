# Fork launcher (proposal, not built)

<!-- Migrated from ignore/claude/design/fork-launcher.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

**Status:** deferred (2026-11-07); not built. The selected approach was [Keep in background](../research/20261107_keep-in-background.md).

Goal: going back to the launcher and launching something shouldn't reload every world. This remains an optional
future direction in [todo.md](../todo.md).

## Why
- Today, after a component, `aplite/__main__.py` `run()` execs a fresh `python -m aplite`, so each launch loads all
  worlds again. The launcher shows a cached list immediately and loads in a thread, so the wait shows up when picking
  something within ~2.5s of the launcher opening.
- World load measured 2026-11-07 (container, warm bytecode cache): 3.2s, now 2.5s after the `_speedups` build and the
  osu source patch. What's left is reading apworlds plus world data (platinum/celeste tables, pokemon json/yaml, albw's
  native lib extraction). Details in [Pre-records history](../research/20261102_pre-records-history.md) (2026-11-07).

## Rejected alternatives
- Lazy per-component world loading: no reliable way to know which components need every world (registries,
  SNI/BizHawk handlers, UT, Generate...); a wrong guess fails silently.
- Lazy or faster datapackage checksum: only 0.05s saved and a core edit to worlds/AutoWorld.py.
- albw extraction cache: rewrites their loader for 0.2s; a stale native lib is the failure mode.

## Design
1. The parent shows the launcher as now (cached list, worlds load in a thread).
2. On a pick: wait for the load, check `threading.enumerate()` is only MainThread, then `os.fork()`. The child runs
   the component with worlds already loaded (instant start).
3. The parent waits; the child's exit code says what's next: back to the launcher (shown again in the parent, no
   reload), quit, or reload.
4. Reload = the parent execs itself fresh (today's relaunch). Triggered by:
   - a "Reload worlds" launcher action (Linux only);
   - automatically after components that change state the parent loaded: Install APWorld, the apworld manager, the
     settings editor (host.yaml). To check when building: Generate Template Options, options creator, others.
5. Ctrl+C keeps default behavior (user: it should quit the whole app, as today). The parent waits for the child to
   exit (clients like Burnout 3 catch KeyboardInterrupt and shut down), then quits instead of showing the launcher,
   so no output lands after the shell prompt.
6. Fallback to today's relaunch: Windows (no fork), any stray thread before forking, macOS (fork after loading is
   risky with system libraries), and an escape hatch env var (e.g. `APLITE_NO_FORK=1`). No user-facing setting.

## Measured facts
- After `load()`: only MainThread alive (fork-safe), 2818 modules, ~300MB RSS.
- Child memory: shared copy-on-write, but refcounting dirties pages; guess 100-300MB extra while a client runs
  (not measured).
- Python reseeds `random` in forked children (os.register_at_fork), so seeds aren't shared.

## Risks
- Two code paths (fork on Linux, relaunch on Windows); the user runs Linux, so Windows gets less use (it's today's
  code, though).
- The parent runs the launcher repeatedly: whatever a launcher run leaves behind (terminal modes, fds, logging
  handlers) carries into children and the next launcher run. Most likely source of odd bugs; pty tests catch the
  visible ones.
- Stale state when a state-changing component is missing from the reload list (fix: Reload worlds).

## Work
Moderate, mostly `aplite/__main__.py` (run loop, exit codes) and `nav` (next_step -> exit code). Tests: smoke and
behavior already do launcher -> component -> launcher round trips; add Reload and ctrl+C during a CLI script.

## Decision

The user chose the background-spares design instead (see [Keep in background](../research/20261107_keep-in-background.md)).
The fork launcher is kept here for context in case the spares approach is revisited.
