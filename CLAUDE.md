# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

A GTK4-based fullscreen power management overlay for Arch Linux. Provides shutdown, restart, suspend, hibernate, lock, and logout via themed SVG buttons on a transparent fullscreen window. Ships as `archlinux-logout` in the `nemesis_repo` package repo.

## Running

```bash
python3 usr/share/archlinux-logout/archlinux-logout.py
```

Or if installed system-wide:

```bash
archlinux-logout
```

## Linting

```bash
flake8 usr/share/archlinux-logout/
flake8 usr/share/archlinux-betterlockscreen/
```

Max line length is 120. Always run flake8 before considering any Python change done.

## Translations (since 2026-10-31)

- Two gettext domains: `archlinux-logout` (`alo_i18n.py`) and `archlinux-betterlockscreen` (`abl_i18n.py`), catalogs in
  `usr/share/locale`, the choice in `~/.config/<app>/prefs.json` (never in `archlinux-logout.conf`); `ALO_LANGUAGE` /
  `ABL_LANGUAGE` beat it and the system language. Dropdown top right in the settings window and in BetterLockScreen.
- Every visible string goes through `_()` as a whole sentence with named placeholders. Button labels stay short and
  the shortcut keys never change with the language. Never translated: theme names, commands, config keys, logs.
- After changing any visible text: `po/archlinux-logout/make-mo.sh` and/or `po/archlinux-betterlockscreen/make-mo.sh`.
  Edit menu entries in `po/<app>/<app>.desktop.in`, never in `usr/share/applications/` (overwritten).
- Never start the logout overlay in an automated test: its power keys are live. Screenshot only `--settings` and
  BetterLockScreen.
  Exception (Erik, 2026-12-28): inside a test VM it may be opened, with no keys but Super + X and Escape. `tests/test_lock.py` never opens it.
- BetterLockScreen has no lock/pid file (removed 2026-11-01): `Gtk.Application` is the single-instance guard, and
  "Restart now" re-execs in the same PID, so any lock file trips over itself. Don't bring one back.

## Architecture

The main app lives in [usr/share/archlinux-logout/](usr/share/archlinux-logout/) across three files with strict separation of concerns:

- [archlinux-logout.py](usr/share/archlinux-logout/archlinux-logout.py) — `TransparentWindow` (GTK4 `ApplicationWindow` subclass). Owns the app lifecycle, keyboard shortcuts, monitor detection, and all power action handlers. Reads config, wires signals, handles save-on-change.
- [GUI.py](usr/share/archlinux-logout/GUI.py) — pure UI builder, no logic. Called once to construct the widget tree (overlay, buttons, settings popover). Returns widget references back to the main window.
- [Functions.py](usr/share/archlinux-logout/Functions.py) — utilities: config parsing, icon loading, DE detection, theme enumeration, session type detection, lock file management.

### Config layering

System defaults at `/etc/archlinux-logout.conf`; user overrides at `~/.config/archlinux-logout/archlinux-logout.conf`. Both are INI-format with `[settings]`, `[commands]`, `[binds]`, and `[themes]` sections. The app reads system defaults first, then overlays user config.

### Lock screen (X11, since 2026-12-30)

`/etc/betterlockscreenrc` is written by the recipe's `readme.install`, never shipped. It sources `betterlockscreen-hooks.sh`, which starts `lock_on_top.py` at every
lock (no notifications on top). `login-lock-screen.sh` makes a new user's first picture. A test must send an **urgent** notification with a compositor running, and
look at the real screen output: an x11grab recording does not show what the compositor draws.

### Desktop environment detection

`Functions.py::_detect_desktop()` maps 50+ DEs and WMs (X11 and Wayland) to their correct logout commands. If you add support for a new WM, add it here. The main window checks `DESKTOP_SESSION`, `XDG_CURRENT_DESKTOP`, and running process names to identify the DE.

### Theme system

Themes live in `usr/share/archlinux-logout-themes/themes/<theme-name>/`. Each theme provides SVG icons for all 7 actions (`shutdown.svg`, `restart.svg`, etc.) plus `*_blur.svg` hover-state variants and a `theme.css`. Hover effects show the blur variant after a 2-second delay. Adding a theme means adding a directory with all required SVGs.

### Icon loading

Icons are loaded asynchronously in a background thread (via `threading`) to avoid blocking the GTK main loop. Do not move icon loading back to the main thread.

### Multi-monitor / session detection

The menu goes to `show_on_monitor` (number or connector name), else the monitor with the pointer (X11, `xdotool`), else the first one. The other monitors are dimmed by `_dim_when_settled()`, which first waits until the menu really sits on one monitor.

- X11 window managers ignore GTK4's `fullscreen_on_monitor()` and open windows at the pointer (seen on xfwm4). So the pointer is moved to a configured monitor first, and the dim windows are override-redirect windows from `x11_dim.py`, never GTK windows: those land on top of the buttons.
- Test every change here on dusk (never reports fullscreen) and herbstluftwm without `detect_monitors` (one big monitor): both broke once.
- Wayland uses GTK windows with the menu's key controller, because the compositor may focus the last one opened.

The `archlinux-betterlockscreen` companion app handles lock screen caching with blur effects.

### Artix Linux

The main window detects Artix at startup and substitutes `openrc`-compatible power commands in place of `systemctl` equivalents.

## Current State (2026.05.03)

Both apps are clean against project coding rules and GTK4 API correctness:

- All `subprocess.call()` and `os.system()` GUI-callback violations fixed
- All unused callback params named `_widget` / `_flowbox`
- All `Gtk.Image.set_from_pixbuf()` (GTK3 deprecated) replaced with `Gtk.Picture` + `Gdk.Texture.new_for_pixbuf()`
- GTK4 signal handler signatures verified correct throughout
- `_get_logout()` has a session-agnostic `pkill <name>` fallback for unrecognised WMs
- `Gtk.AlertDialog` (GTK 4.10+) is safe — Arch ships GTK 4.16+

## Maybe Todos (performance)

- **Parallelize SVG loading** — replace single background thread in `_load_pixbufs_async` with `ThreadPoolExecutor(max_workers=4)`. Icons fill in ~4x faster; small change, high impact on perceived load time vs GTK3 variant.
- **Pre-cache hover textures** — extend `_load_pixbufs_async` to also load all `*_blur.svg` variants and store as `self._textures[key]`. Then `on_mouse_in`/`on_mouse_out` swap paintables instead of re-decoding SVG from disk on every hover event.
- **Move `xdotool` call after `present()`** — currently `display_on_monitor()` blocks window from appearing while xdotool runs (50–150ms on X11). Restructure so window presents first, then resolves monitor.
- **Remove `from distro import id` at class body level** — runs at import time before `__init__`; move into `__init__` to defer the file I/O.

## Known Non-Issues

- Markdown linter (MD036/MD032) warns on CHANGELOG.md — pre-existing format, intentional
- `dbus-launch` warning at startup when run outside a full desktop session — env issue, not a code bug; solvable via launcher script wrapping with `dbus-run-session` if needed
