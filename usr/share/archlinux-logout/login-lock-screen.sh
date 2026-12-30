#!/bin/bash
# Kiro: at login, make the lock screen's picture when the user has none (started by /etc/X11/xinit/xinitrc.d/92-archlinux-logout-lock.sh).
# Why: betterlockscreen has no picture until somebody makes one, so a new user's first lock was black.
# Runs unseen at every X11 login: no colours, no banners. Listed in Kiro-HQ/TEMPLATE_EXCLUSIONS.md.
set -euo pipefail

picture="/usr/share/archlinux-betterlockscreen/wallpapers/wallpaper.jpg"
cache="${XDG_CACHE_HOME:-$HOME/.cache}"

[ -e "$cache/betterlockscreen" ] && exit 0
[ -f "$picture" ] && command -v betterlockscreen >/dev/null || exit 0

# made next to the cache and moved in one go: a half-made folder would count as "there is a picture"
mkdir -p "$cache"
work="$(mktemp -d "$cache/betterlockscreen-new.XXXXXX")"
trap 'rm -rf "$work"' EXIT
XDG_CACHE_HOME="$work" nice -n 19 betterlockscreen -u "$picture"
if [ -s "$work/betterlockscreen/current/lock_dim.png" ] && [ ! -e "$cache/betterlockscreen" ]; then
    mv -T "$work/betterlockscreen" "$cache/betterlockscreen"
fi
