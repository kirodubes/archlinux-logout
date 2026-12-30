#!/usr/bin/env python3
"""Keep the i3lock window above everything while the screen is locked (X11).

i3lock raises itself when the X server says it is covered. Under a compositor (picom, fastcompmgr) the server never
says so, and notifications stayed on top of the lock screen, readable for everybody. This watches the root window and
raises i3lock again when another window appears or moves up. The notifications are still there after the unlock.
Started by betterlockscreen-hooks.sh before the lock; ends with the lock window. Plain ctypes: no extra package.
"""

import ctypes as c
import ctypes.util
import select
import sys
import time

DESTROY_NOTIFY, UNMAP_NOTIFY, MAP_NOTIFY, CONFIGURE_NOTIFY = 17, 18, 19, 22
SUBSTRUCTURE_NOTIFY_MASK = 1 << 19
START_LIMIT = 30  # seconds for i3lock to appear


class StructureEvent(c.Structure):
    """The part that Map, Unmap, Destroy and Configure events have in common."""

    _fields_ = [("type", c.c_int), ("serial", c.c_ulong), ("send_event", c.c_int), ("display", c.c_void_p),
                ("event", c.c_ulong), ("window", c.c_ulong)]


class Event(c.Union):
    """XEvent: Xlib writes 24 longs."""

    _fields_ = [("any", StructureEvent), ("pad", c.c_long * 24)]


class ClassHint(c.Structure):
    """XClassHint."""

    _fields_ = [("name", c.c_void_p), ("cls", c.c_void_p)]


ERROR_HANDLER = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_void_p)


def load():
    """Return libX11 with the argument types of the calls used here."""
    x = c.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
    window = c.c_ulong
    x.XOpenDisplay.restype = c.c_void_p
    x.XOpenDisplay.argtypes = [c.c_char_p]
    x.XDefaultRootWindow.restype = window
    x.XDefaultRootWindow.argtypes = [c.c_void_p]
    x.XSelectInput.argtypes = [c.c_void_p, window, c.c_long]
    x.XQueryTree.argtypes = [c.c_void_p, window, c.POINTER(window), c.POINTER(window),
                             c.POINTER(c.POINTER(window)), c.POINTER(c.c_uint)]
    x.XGetClassHint.argtypes = [c.c_void_p, window, c.POINTER(ClassHint)]
    for name in ("XFlush", "XPending", "XConnectionNumber", "XFree"):
        getattr(x, name).argtypes = [c.c_void_p]
    x.XRaiseWindow.argtypes = [c.c_void_p, window]
    x.XNextEvent.argtypes = [c.c_void_p, c.POINTER(Event)]
    return x


def is_i3lock(x, display, window):
    """Tell whether window belongs to i3lock."""
    hint = ClassHint()
    if not x.XGetClassHint(display, window, c.byref(hint)):
        return False
    names = [c.string_at(p) for p in (hint.name, hint.cls) if p]
    for pointer in (hint.name, hint.cls):
        if pointer:
            x.XFree(pointer)
    return b"i3lock" in names


def top_windows(x, display, root):
    """Return the windows directly on the root window."""
    parent, children, count = c.c_ulong(), c.POINTER(c.c_ulong)(), c.c_uint()
    if not x.XQueryTree(display, root, c.byref(c.c_ulong()), c.byref(parent), c.byref(children), c.byref(count)):
        return []
    windows = [children[i] for i in range(count.value)]
    if children:
        x.XFree(children)
    return windows


def main():
    """Watch the root window until the lock window is gone."""
    x = load()
    # a window may vanish between its event and our question about it: Xlib's own handler would end the program
    ignore_errors = ERROR_HANDLER(lambda _display, _error: 0)
    x.XSetErrorHandler(ignore_errors)
    display = x.XOpenDisplay(None)
    if not display:
        return 1
    root = x.XDefaultRootWindow(display)
    x.XSelectInput(display, root, SUBSTRUCTURE_NOTIFY_MASK)
    lock = next((w for w in top_windows(x, display, root) if is_i3lock(x, display, w)), None)
    started, event = time.monotonic(), Event()
    while True:
        if not x.XPending(display):
            if lock is None and time.monotonic() - started > START_LIMIT:
                return 1
            select.select([x.XConnectionNumber(display)], [], [], 5)
            continue
        x.XNextEvent(display, c.byref(event))
        kind, window = event.any.type, event.any.window
        if window == lock:
            if kind in (DESTROY_NOTIFY, UNMAP_NOTIFY):
                return 0
        elif kind in (MAP_NOTIFY, CONFIGURE_NOTIFY):
            if lock is None and kind == MAP_NOTIFY and is_i3lock(x, display, window):
                lock = window
            if lock is not None:
                x.XRaiseWindow(display, lock)
                x.XFlush(display)


if __name__ == "__main__":
    sys.exit(main())
