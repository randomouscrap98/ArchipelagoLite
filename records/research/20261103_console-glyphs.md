# Console glyph coverage (researched 2026-11-03)

<!-- Migrated from ignore/claude/research/glyphs.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Why: aplite/glyphs.py keeps to "safe" glyphs. Question: are quadrants ▖▗▘▝ (U+2596-259F) usable for border corners?

- conhost: Consolas and Lucida Console have only the CP437 blocks ▀▄█▌▐░▒▓ (no quadrants, no eighths, no ▔▕)
  (fileformat.info block views). Raster "Terminal" font: CP437 (inferred). Win10 conhost has NO font fallback
  (microsoft/terminal #219, #18042); Win11 conhost reportedly does (#18042 comment). Cascadia Mono/Code: all 32 block
  elements (cmap of v2407.24); unverified whether Win11 conhost lists Cascadia.
- Windows Terminal: font fallback yes (#2664); since 1.21 `font.builtinGlyphs` (default on) draws box drawing + block
  elements itself (PR #16729). Default font Cascadia Mono.
- Linux tty (PSF fonts from kbd 2.6.4, console-setup 1.249, Terminus 4.49.1): NO stock console font has quadrants or
  eighths. default8x16, eurlatgr (Fedora default), kernel VGA (Arch default, inferred): the 8 CP437 blocks.
  Debian/Ubuntu console-setup fonts (Lat15-Fixed16, Uni2-*, Uni3-Terminus*) and Lat2-Terminus16 / ter-v*: only █░▒
  (no ▀▄▌▐!). Missing glyph: kernel tries ucs_get_fallback(), then U+FFFD, else inverse '?' (drivers/tty/vt/vt.c);
  still one cell.
- scripts/aplite/psfcov.py: PSF font unicode-table coverage (fonts: kbd, console-setup, terminus tarballs).
- Conclusion: quadrants unsafe for conhost (Win10) and every tty. Half blocks fine on conhost/Fedora/Arch, but render
  as fallback/'?' on Debian/Ubuntu ttys.
