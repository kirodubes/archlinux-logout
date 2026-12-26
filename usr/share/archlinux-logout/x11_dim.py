"""Dark cover windows for X11 that bypass the window manager."""
import ctypes
import ctypes.util

# X.h / Xlib.h constants
_CW_BACK_PIXEL = 1 << 1
_CW_OVERRIDE_REDIRECT = 1 << 9
_CW_DONT_PROPAGATE = 1 << 12
_POINTER_EVENTS = (1 << 2) | (1 << 3) | (1 << 6)  # button press, button release, motion
_XA_CARDINAL = 6
_PROP_MODE_REPLACE = 0


class _SetWindowAttributes(ctypes.Structure):
    _fields_ = [
        ("background_pixmap", ctypes.c_ulong),
        ("background_pixel", ctypes.c_ulong),
        ("border_pixmap", ctypes.c_ulong),
        ("border_pixel", ctypes.c_ulong),
        ("bit_gravity", ctypes.c_int),
        ("win_gravity", ctypes.c_int),
        ("backing_store", ctypes.c_int),
        ("backing_planes", ctypes.c_ulong),
        ("backing_pixel", ctypes.c_ulong),
        ("save_under", ctypes.c_int),
        ("event_mask", ctypes.c_long),
        ("do_not_propagate_mask", ctypes.c_long),
        ("override_redirect", ctypes.c_int),
        ("colormap", ctypes.c_ulong),
        ("cursor", ctypes.c_ulong),
    ]


def cover(rectangles, opacity):
    """Cover each (x, y, width, height) with black; return the connection that keeps the covers open."""
    x11 = ctypes.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XDefaultScreen.argtypes = [ctypes.c_void_p]
    for name in ("XDefaultRootWindow", "XInternAtom", "XCreateWindow", "XBlackPixel"):
        getattr(x11, name).restype = ctypes.c_ulong
    x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x11.XBlackPixel.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    x11.XCreateWindow.argtypes = [
        ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int, ctypes.c_uint, ctypes.c_uint,
        ctypes.c_uint, ctypes.c_int, ctypes.c_uint, ctypes.c_void_p, ctypes.c_ulong,
        ctypes.POINTER(_SetWindowAttributes),
    ]
    x11.XStoreName.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_char_p]
    x11.XChangeProperty.argtypes = [
        ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_ulong), ctypes.c_int,
    ]
    x11.XMapRaised.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    x11.XFlush.argtypes = [ctypes.c_void_p]

    display = x11.XOpenDisplay(None)
    if not display:
        return None
    attributes = _SetWindowAttributes(
        background_pixel=x11.XBlackPixel(display, x11.XDefaultScreen(display)),
        do_not_propagate_mask=_POINTER_EVENTS,
        override_redirect=1,
    )
    opacity_atom = x11.XInternAtom(display, b"_NET_WM_WINDOW_OPACITY", 0)
    opacity_value = ctypes.c_ulong(int(max(0.0, min(1.0, opacity)) * 0xFFFFFFFF))
    for x, y, width, height in rectangles:
        window = x11.XCreateWindow(
            display, x11.XDefaultRootWindow(display), x, y, width, height, 0, 0, 0, None,
            _CW_BACK_PIXEL | _CW_OVERRIDE_REDIRECT | _CW_DONT_PROPAGATE, ctypes.byref(attributes),
        )
        x11.XStoreName(display, window, b"archlinux-logout-dim")
        x11.XChangeProperty(
            display, window, opacity_atom, _XA_CARDINAL, 32, _PROP_MODE_REPLACE, ctypes.byref(opacity_value), 1
        )
        x11.XMapRaised(display, window)
    x11.XFlush(display)
    return display
