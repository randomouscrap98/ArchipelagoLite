# Post-lite.15 maintenance

<!-- Migrated from ignore/claude/changelog and history.md on 2026-12-11. Links rewritten; content kept as a historical record. -->

**Date:** 2026-11-29  
**Status:** complete


## Summary

Self-host command history and the move to the Arch container.

## Work log

The entries below are the dated work-log records from the retired notes wiki. The complete raw log is [Pre-records history](../research/20261102_pre-records-history.md).

### 2026-11-29

- 2026-11-29: self-host server console input now uses the client's CommandInput (up/down command history; no
  suggester). Pilot-checked: up/up/down/down recalls /help, /players, then clears.

- 2026-11-29: container is now Arch (glibc, bash, cc, pacman), was Alpine/musl (user). dolphin-memory-engine builds,
  so The Wind Waker Client passes smoke: removed from EXPECTED_FAIL (30 ok, 0 unexpected). musl/apk notes in
  aplite architecture, setup-env.sh, tui-viability.md, background-process.md marked historical. Untested on Arch: the
  AppImage build (mksquashfs not installed) and running SNI/bundled python directly. Picker smoke case failed once
  (typed path not picked), passed 3 reruns: flaky.
