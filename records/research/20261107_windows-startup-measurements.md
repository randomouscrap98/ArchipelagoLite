# Windows startup measurements

<!-- Migrated from ignore/claude/research/windows-vm.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

**Date:** 2026-11-07  
**Status:** historical measurements

A Windows 10 Enterprise LTSC 2021 (evaluation, build 19044, 64-bit) VM with 4 cores, 6 GB RAM and Defender on,
used to test the Windows distribution. The built-in worlds and the user's 39 custom apworlds were measured.

## Results: built-in worlds (Defender on)

Script: `python -c "import aplite.__main__; load()"` with the Windows launcher's environment. Total = whole process.

| | lite.8 release | new build (speedups .pyd, packed worlds, per-apworld cache, osu patch) |
|---|---|---|
| first ever start | 26.4s (load 20.5) | 13.2s (load 8.1) |
| warm | 3.4-3.6s | 2.7s |
| after VM reboot | 5.8s / 5.4s | 4.2s |
| `_speedups` | not available | compiled (zig .pyd works) |

## Results: with 39 custom apworlds (119 worlds)

`luigismansion` failed in both builds.

| | lite.8 release | new build |
|---|---|---|
| first start after adding the worlds | 11.1s | 7.5s |
| warm | 5.9s | 3.7-4.0s |
| after VM reboot | 14.7s | 7.3s |

lite.8 looked for `custom_worlds` in `app/`; the new build looks in the top folder.

## Findings

- A fresh Windows install has no `msvcp140.dll` (VC++ runtime), and the dist did not ship it. Worlds using
  `dolphin_memory_engine` (Luigi's Mansion, The Wind Waker, Sunshine, TTYD, Warioworld) failed with
  `DLL load failed`; pywin32's mapi also failed. Same in lite.8.
- Fixed in `build_dist`: app-local DLLs from the `msvc-runtime` wheel. 120 worlds then loaded, none failed.
- Reboot "cold" likely still hits the host's page cache for the qcow2 file. A Defender-off comparison was not done.

## Profile findings

cProfile is roughly 35x slower on Windows; use it only for shares.

- Per-file cost after a reboot: 108 cache files took 0.59s versus the same 38.9 MB as one file taking 0.015s
  (warm: 0.02 vs 0.01). About 5 ms per first open after boot, independent of size (Defender, presumably).
  A start opened about 1,450 files (site-packages 504, apworld zips 443, app 208, stdlib 169, cache 108), so file
  count is the lever on Windows.
- First start recompiled 857 `.pyc` files the build had already made: zip stores 2-second, timezone-less times, so
  extracted sources never matched the timestamp in the `.pyc` (1.65s compile + 857 writes, profiled).
- Apworld zips were opened 265 times per start by `zipfile.ZipFile` (core manifest reads, `pkgutil` data):
  0.68s after reboot.
- First start: 2.83s compiling apworld sources (our cache fills), 3.8s opening 1,715 fresh files.

## After fixes: hash-based .pyc + one apworld cache file

The dist now uses hash-based `.pyc` (no first-start recompile; 0 `.pyc` rewritten) and one apworld cache file
instead of 108.

| | previous build | + fixes |
|---|---|---|
| first start (fresh extract, empty cache) | 16.8s (imports 4.8) | 8.6s (imports 0.9) |
| after reboot | 7.3s | 5.85s |
| warm | 3.7-4.0s | 3.65s |

## Zipped standard library: not worth it

A hand test with `python313.zip` next to `python.exe` (already first on `sys.path`) with 536 stdlib modules
(`.py` + unchecked-hash `.pyc`): after reboot imports went from 1.05/0.97s to 0.82/0.72s, totals within noise
(5.6-6.1s); warm was identical. The ~5 ms per file seen on freshly written cache files did not apply to unchanged
stdlib files (guess: Defender caches scan results for unchanged files). Dropped; site-packages zipping was not tried
for the same reason.

## Official launcher comparison

The official 0.6.8 launcher was installed for comparison. Kivy could not start (OpenGL 2.0 needed; the VM has GDI
Generic 1.1, and the build has no ANGLE). Its window appeared at 8.5-8.7s warm with built-in worlds, before the GL
error, versus our 2.7s warm worlds loaded. Further testing was dropped. A fix, if ever needed, would be Mesa
llvmpipe's `opengl32.dll` next to the executable.

## Notes

- GUI apps must run in the logged-in desktop session, not over SSH. Use a scheduled task with `/IT` and drive it
  with VNC.
- Extracting a dist zip: `tar.exe -xf` is much faster than PowerShell's `Expand-Archive`.
- A test install of lite.12 (rc1-8 build) was kept on the VM for later checks.
