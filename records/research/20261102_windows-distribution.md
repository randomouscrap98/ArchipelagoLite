# Windows distribution research (2026-11-02)

<!-- Migrated from ignore/claude/research/windows-dist.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

**Status:** implemented. The zip now ships `aplite.exe` (from `aplite/launcher_win.c`) plus `aplite_fallback.cmd`;
before that, users ran `aplite.cmd`. The options below are the research that led to that choice.

Current (2026-11-08): the zip ships aplite.exe (aplite/launcher_win.c) + aplite_fallback.cmd. Before: user ran aplite.cmd. Concern (user): users may not want to run a .cmd.
Upstream for comparison: not a single exe; cx_Freeze folder (ArchipelagoLauncher.exe + lib/ + many exes) inside an
Inno Setup installer (inno_setup.iss).

## Single-file options
1. 7-Zip SFX: prebuilt 7zS2.sfx/7zSD.sfx stub + .7z of the tree, runs aplite.cmd after extract. Cross-buildable on
   Linux (cat). Cons: extract per launch (or fixed dir), AV false positives, user data must live outside the extract dir
   (probably fine via Utils.user_path, unverified).
2. Inno Setup installer like upstream: Start menu + uninstaller. Needs ISCC.exe -> wine on Linux.
3. PyInstaller/Nuitka onefile: rejected; no cross-compile, freezing fights apworld/dynamic world loading.

## Better-than-cmd within the zip (preferred if pursued)
- ArchipelagoLite.exe: ~60-80 line C launcher doing aplite.cmd's job (env vars, prefer wt, exit-75 relaunch loop,
  python\python.exe -m aplite). Cross-compile with zig cc (ziglang from PyPI via uv, no system dep), embed data/icon.ico.
- Optionally tidy zip top level (python/, app/ under one subfolder); keep aplite.cmd as fallback.
- Open: console subsystem (simple; console flash before wt relaunch) vs GUI subsystem + AllocConsole (no flash, fiddlier).
- Rejected: distlib/pip script launchers (likely absolute python path, guess), .lnk (relative paths poor).
- Must be tested on a real Windows box.

## Where data lives on Windows (verified in code 2026-11-04)
Utils.home_path has no Windows branch -> falls back to local_path, and user_path = local_path when writable. So the
unzipped folder holds host.yaml, aplite.yaml, Players/, output/, custom_worlds/, logs/ (and any ROMs put there).
Only outside: %LOCALAPPDATA%\Archipelago\Cache (Utils.cache_path via platformdirs): datapackage cache,
aplite\bytecode, aplite\launcher.json. That Cache dir is shared with official Archipelago (same app name); harmless.
Official AP keeps settings/worlds in its own install dir -> no collision.
Upgrade advice for users: unzip over the old folder, or copy host.yaml, aplite.yaml, custom_worlds\, Players\,
output\ into the new one before deleting the old.

## Outcome

- The zip uses the C launcher `aplite.exe`, with `aplite_fallback.cmd` kept for antivirus/SmartScreen blocks.
- The Windows zip is flat (no `ArchipelagoLite` top folder), so it can be extracted into an existing Archipelago
  folder.
- The VC++ runtime DLLs ship next to `python.exe`; without them, dolphin-memory-engine worlds failed on a fresh
  Windows install. Measurements are in [Windows startup measurements](20261107_windows-startup-measurements.md).
- Single-file installers and 7-Zip SFX were not pursued.
