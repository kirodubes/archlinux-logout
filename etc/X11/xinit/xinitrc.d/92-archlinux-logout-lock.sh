#!/bin/sh
# archlinux-logout: at an X11 login, make the lock screen's picture when the user has none. After
# 15 s: by then the desktop has set its screen layout.
# The display manager's Xsession SOURCES this file: no set -e, no exit, nothing that blocks.
# Listed in Kiro-HQ/TEMPLATE_EXCLUSIONS.md.
[ -x /usr/share/archlinux-logout/login-lock-screen.sh ] && \
    (sleep 15; /usr/share/archlinux-logout/login-lock-screen.sh) >/dev/null 2>&1 &
