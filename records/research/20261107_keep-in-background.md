# Keep in background

<!-- Migrated from ignore/claude/research/background-process.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Built 2026-11-07 (`aplite/background.py`, `aplite/background_ui.py`; module summary in
[aplite architecture](20261102_aplite-architecture.md)). User decisions: opt-in, ctrl+p "Background spares" 0-3 (0 = off,
default), no idle timeout, spares load one at a time, memory cost shown (this process's RSS / working set per spare),
off stops the manager right away (idle spares killed; it exits once running opens end). Motivation: a 137-world user
waits 17s warm (41s cold) on every open. Fork launcher ([Fork launcher](../discussions/20261107_fork-launcher.md)) set
aside.

## Spike result (2026-11-07, Windows VM): works in conhost and Windows Terminal
Scripts: [Background spike scripts](20261107_background-spike/README.md) (manager.py, spare.py, client.py; a Textual test app stands in for the launcher, a
sleep for the world load). Windows Terminal 1.25 portable is in `C:\ArchipelagoLite\wt`.

- Pipe: `multiprocessing.connection` over `\\.\pipe\aplite-spike`. Manager started by the first client with
  `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP`; spares with `CREATE_NO_WINDOW`.
- Handoff: client sends pid, cwd, argv, env; the spare closes fds 0-2, `FreeConsole()`, `AttachConsole(client_pid)`,
  opens `CONIN$`/`CONOUT$` (land on fds 0/1, `os.dup` gives 2), `SetStdHandle` for all three, adopts cwd/env/argv,
  runs the app. The client ignores Ctrl+C (`SetConsoleCtrlHandler(None, True)`), waits on the spare's process
  handle and exits with its exit code.
- Measured: handoff 3ms (warm spare), plus the thin client's own Python start. Rendering, typing, resize, true color
  (WT), Ctrl+C as a key, exit code, output after the app, 5 warm opens in a row per console: all fine.
- Closing the window mid-app kills that spare and its client; manager and the next spare survive. A manager started
  from inside a Task Scheduler task also survived its window closing (CREATE_BREAKAWAY_FROM_JOB was refused there).
- `--quit` over the pipe: manager and idle spare gone.

Gotchas found:
- `os.dup2(new, 0..2)` after attaching crashed the spare intermittently in WT with 0xC0000409 (fail-fast): fds 0-2
  still held the freed console's handles; closing them first fixed it (5/5 WT, 4/4 conhost after).
- Without fds 0-2 pointing at the new console, Textual's first size read is the hidden console's 80x25.

## The build (differences from the spike)
- Address: per user + hostname + install (sha1). Windows `\\.\pipe\aplite-<key>`; Linux socket in
  `$XDG_RUNTIME_DIR` or `<tmp>/aplite-<uid>` (must be ours, 0700, else background is off), flock'd `.lock` file so
  one manager per install. Hostname because the container shares /tmp with the host.
- Windows attach: fds 0-2 first dup2'd to NUL while the old console handles are still valid, then FreeConsole /
  AttachConsole, CONIN$/CONOUT$ dup2'd onto 0-2 (never free: the load thread may open files meanwhile).
- Linux: the thin client passes fds 0-2 (send_fds) via the manager; the spare dup2s them. No controlling tty, so the
  thin client forwards SIGWINCH/INT/QUIT/HUP/TERM/CONT and ignores TSTP/TTIN/TTOU.
- The thin client waits for the manager's exit message (the spare is the manager's child: Popen.wait). Only if the
  manager dies does it watch the process itself (Windows OpenProcess; Linux /proc polling: the old Alpine container's
  musl Python had no os.pidfd_open, which crashed the first version).
- Spares hand off mid-load; `__main__.load()` has a lock (the spare's load thread and the launcher worker both call it).
- Back to the launcher in a spare exits RELAUNCH (75); the thin client loops for the next spare (no execve chain).
- Stale check at handoff: fingerprint (names/sizes/mtimes, skipping `__pycache__`/.pyc/.tmp) of custom_worlds,
  worlds/, aplite/, host.yaml; stale -> all waiting spares killed, a fresh one takes the open mid-load.
- Prefs and glyph mode are re-read after handoff (aplite.yaml may have changed; WT_SESSION/TERM come from the opener).

## Updates
- The manager stamps its own background.py and the dist's `_version.txt` (size, mtime) at start and checks them on
  every open: changed (any update, a git pull) -> declines that open (normal load), kills idle spares, exits once
  running opens end; a later normal open starts a new manager. No protocol constant to bump.
- Windows locks python.exe/DLLs/.pyd files a manager or spare has loaded, so extracting an update over a running
  install fails: the popup and release notes say to turn spares off before updating (or reboot). Extracting to a new
  folder orphans the old manager (different pipe) until reboot. Rejected: running Python from a temp copy (every
  native module would need copying; python.exe in %TEMP% looks like malware to AV). Option kept for later: a manager
  watcher that exits when install files change (likely wins the race since `app\` extracts before `python\`; untested).

## Measured
- Linux (container, 125 worlds, 4s load): launcher from a warm spare 0.22s, Text Client 0.22s; stale -> launcher in
  0.45s with "Loading worlds…", list complete ~4s later. bgtest.py: 11/11.
- Windows VM (conhost + WT 1.25, 123 worlds, ~4.5s load): reopen fully loaded in ~1.2s from Enter (includes cmd +
  thin client Python start), new WT window loaded within 3s of launching; Text Client, Ctrl+L (75 -> next spare),
  quit, off from the modal, first-open-after-reboot starts the manager. 462 MB per spare (working set).
- Thin-client cost with background off: one hash + a failed connect; `multiprocessing.connection` imported lazily;
  the rest of background.py's imports are imported by aplite anyway.

## Gotchas
- The dist's .pyc files are unchecked-hash: copying new sources over a build needs `app\aplite\__pycache__` deleted.
- Load-time output (pkg_resources warnings, manifest notes) goes to the spare's hidden console/devnull, so a spare's
  terminal is cleaner than a normal start's.
