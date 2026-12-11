# Client fixes updates

<!-- Migrated from ignore/claude/design/client-fixes-updates.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Per-world client fixes ship between releases without a version bump (decided with the user 2026-11-15).

## Files
- `aplite/fixes/fixes.py`: every fix (`FIXES`, game -> `Fix`), every source patch (`PATCHES`, machinery in
  `aplite/source_patches.py`) plus `LOG`, an append-only list of one line per change.
  `len(LOG)` is the revision: a longer LOG is newer. No numbers to bump, no hashes, no clocks.
- `aplite/client_fixes.py`: machinery (`Fix`, `NullUI`, stub imports, `apply`, `install`), reading a fixes file
  without running it (`read_log`, `read_entries` via `ast`), `active_path`, `game_for_traceback`, `--check`.
- `aplite/fixes_update.py`: download from main
  (`raw.githubusercontent.com/randomouscrap98/ArchipelagoLite/main/aplite/fixes/fixes.py`), crash notice, install /
  uninstall, the "Manage Client Fixes" launcher screen (pushed on the launcher like Documentation; restarts the launcher on close after an install/remove).
- `aplite/fixes/check.sh`: fails if fixes.py differs from origin/main or from the last release tag before HEAD
  without a longer LOG. release.sh and build_dist.sh run it; the user runs it before pushing a fixes-only change.
  `--pick [N]` (feature branch, clean tree; Nth-last commit, default 1, changes only fixes.py): checks, cherry-picks it
  onto local main, checks again, switches back; refuses if main already has it. Never pushes.

## Rules
- Active file: the downloaded copy (`Utils.user_path("aplite_client_fixes.py")`) while its LOG is longer than the
  bundled one's; otherwise the bundled file, and a stale download is deleted. A download that fails to load (made for
  a newer aplite) falls back to the bundled file. Loaded with exec (not import: no `__pycache__` in the user folder).
- `Fix.versions` / `Patch.versions`: apworld world_version strings it was made for. Only limits the crash notice
  (user, 2026-11-15: fixes often keep working on later versions); fixes and patches always apply. Empty = notice for
  all versions.
- Loading: `client_fixes.load()` runs from `bytecode_cache.install()` (before any apworld import, since source
  patches apply at import) and fills `FIXES` and `source_patches.PATCHES`; `client_fixes.install()` after worlds load.
- Network only (1) on Check in the menu, (2) after a client crash, once per game per run. Install only on the
  user's click; install first loads the file (refused if it doesn't load here).
- Crash detection: `tui.LogBuffer.emit` passes ERROR records with a traceback (while a client TUI runs) to
  `fixes_update.on_error`; `__main__.report_crash` calls `crash_notice` for crashes outside the TUI. The game comes
  from the innermost `worlds.<pkg>` frame. Notice only if the remote LOG is longer and its entry for the game differs
  from the local one (or there's a new source patch for that game's package) and it was made for the installed version. Direct launches (no launcher) re-raise: no notice.
- Source checkouts (no `_version.txt`): menu and notice say "git pull"; no install.

## Tests
`scripts/aplite/fixes_update_check.py` (run with TMPDIR=scratchpad) and `scripts/aplite/client_fixes_check.py`.
