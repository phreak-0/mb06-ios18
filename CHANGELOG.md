# Changelog

## v1.1.0-beta — 2026-12-28

- Album covers in the song list (MP3 with an embedded JPEG).
- "Songs" title above the song list.
- iOS status bar: bold clock digits, iOS battery, no grey boxes, no icon over the hour.
- Fixed list layouts: each list style now gets its own row layout (song text no longer under the cover).
- List names no longer scroll (the scroll redraw broke the covers).
- Games title and home-screen labels centred.

## v1.0.0-beta — 2026-12-27

First public release. Tested on one AiWorth MB06.

- iOS dark palette for every theme image, pure black backgrounds.
- "iPod" boot screen.
- iOS-style home screen grid with labels.
- Apple Music-style lists and Settings rows.
- Song list with 5 rows of 56 px and a cover tile.
- Apple Music-style Now Playing layout.
- iOS lock-screen layout for the always-on clock.
- Games app (Breakout, Highway) in place of Radio.
- Patch tool (`patch/mb06patch.py`) and one-command build (`build.sh`).
