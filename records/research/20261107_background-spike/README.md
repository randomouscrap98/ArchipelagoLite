# Background spike scripts

<!-- Migrated from ignore/claude/research/bg-spike/index.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Spike code from 2026-11-07, run on the Windows VM (paths assume `C:\ArchipelagoLite\spike`). Results and design:
[Keep in background](../20261107_keep-in-background.md).

- `manager.py`: named-pipe manager that keeps warm spare processes
- `spare.py`: a spare: pre-loads, waits to be handed a console
- `client.py`: the Textual test app standing in for the launcher
- `common.py`: shared pipe address, paths, logging
- `run.bat`, `c.bat`, `wt.bat`: launch the client directly, in conhost, or in Windows Terminal
