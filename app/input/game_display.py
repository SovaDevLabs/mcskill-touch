"""Use a smaller framebuffer for the game while keeping the full launcher UI."""
import ctypes as C
from pathlib import Path
import time

I, U, L, P = C.c_int, C.c_uint, C.c_ulong, C.c_void_p
B = C.c_char_p
ref = C.byref
GAME_SIZE = (960, 540)


class Mode(C.Structure):
    _fields_ = [("id", L), ("width", U), ("height", U), ("clock", L),
                ("hsync_start", U), ("hsync_end", U), ("htotal", U), ("hskew", U),
                ("vsync_start", U), ("vsync_end", U), ("vtotal", U), ("name", B),
                ("length", U), ("flags", L)]


class Resources(C.Structure):
    _fields_ = [("time", L), ("config_time", L), ("ncrtc", I), ("crtcs", C.POINTER(L)),
                ("noutput", I), ("outputs", C.POINTER(L)), ("nmode", I), ("modes", C.POINTER(Mode))]


class Size(C.Structure):
    _fields_ = [("width", I), ("height", I), ("mm_width", I), ("mm_height", I)]


class GameDisplay:
    def __init__(self, desktop):
        from xdesktop import fn
        self.x, self.d, self.root = desktop, desktop.d, desktop.root
        self.base = desktop.width, desktop.height
        r = C.CDLL("libXrandr.so.2")
        self.get_resources = fn(r, "XRRGetScreenResources", C.POINTER(Resources), P, L)
        self.free_resources = fn(r, "XRRFreeScreenResources", None, C.POINTER(Resources))
        self.create_mode = fn(r, "XRRCreateMode", L, P, L, C.POINTER(Mode))
        self.add_mode = fn(r, "XRRAddOutputMode", None, P, L, L)
        self.info = fn(r, "XRRGetScreenInfo", P, P, L)
        self.sizes = fn(r, "XRRConfigSizes", C.POINTER(Size), P, C.POINTER(I))
        self.set_config = fn(r, "XRRSetScreenConfig", I, P, P, L, I, C.c_ushort, L)
        self.free_config = fn(r, "XRRFreeScreenConfigInfo", None, P)
        self.get_property = fn(desktop.x, "XGetWindowProperty", I, P, L, L, C.c_long, C.c_long,
                               I, L, C.POINTER(L), C.POINTER(I), C.POINTER(L), C.POINTER(L), C.POINTER(P))
        self.xfree = fn(desktop.x, "XFree", I, P)
        self.resize_client = fn(desktop.x, "XMoveResizeWindow", I, P, L, I, I, U, U)
        intern = fn(desktop.x, "XInternAtom", L, P, B, I)
        self.atoms = {n: intern(self.d, n.encode(), 0) for n in (
            "_NET_ACTIVE_WINDOW", "_NET_WM_PID", "WM_CLASS", "_NET_CLIENT_LIST")}
        self.next_check = 0.0
        self.game_window = None
        self.ready = self.base[0] >= GAME_SIZE[0] and self.base[1] >= GAME_SIZE[1] and self._offer_mode()

    def _offer_mode(self):
        resources = self.get_resources(self.d, self.root)
        if not resources:
            return False
        try:
            available = resources.contents
            if available.noutput != 1:
                return False
            if any((m.width, m.height) == GAME_SIZE for m in available.modes[:available.nmode]):
                return True
            mode = Mode(0, *GAME_SIZE, 40780000, 992, 1088, 1216, 0,
                        541, 544, 559, b"960x540", 7, 2 | 4)
            mid = self.create_mode(self.d, self.root, ref(mode))
            if not mid:
                return False
            self.add_mode(self.d, available.outputs[0], mid)
            self.x.sync(self.d, 0)
            return True
        finally:
            self.free_resources(resources)

    def set_size(self, target):
        info = self.info(self.d, self.root)
        if not info:
            return False
        try:
            count = I()
            sizes = self.sizes(info, ref(count))
            for idx, size in enumerate(sizes[:count.value]):
                if (size.width, size.height) == target:
                    # RandR 1.1 config resizes the CRTC and root together on Xvfb.
                    return self.set_config(self.d, info, self.root, idx, 1, 0) == 0
            return False
        finally:
            self.free_config(info)

    def prop(self, win, name):
        kind, fmt, count, rem, ptr = L(), I(), L(), L(), P()
        result = self.get_property(self.d, win, self.atoms[name], 0, 256, 0, 0,
                                   ref(kind), ref(fmt), ref(count), ref(rem), ref(ptr))
        if not ptr:
            return None
        try:
            if result == 0 and fmt.value == 32:
                return list(C.cast(ptr, C.POINTER(L))[:count.value])
            if result == 0 and fmt.value == 8:
                return C.string_at(ptr, count.value)
            return None
        finally:
            self.xfree(ptr)

    def is_game(self, window):
        if not window:
            return False
        pid = self.prop(window, "_NET_WM_PID")
        classes = self.prop(window, "WM_CLASS") or b""
        if not pid or not isinstance(classes, bytes):
            return False
        try:
            exe = Path(f"/proc/{pid[0]}/exe").readlink()
        except OSError:
            return False
        return (exe.parts[-5:-3] == ("McSkill", "java") and exe.parts[-2:] == ("bin", "java")
                and any(token in classes.lower() for token in (b"minecraft", b"lwjgl")))

    def poll(self):
        if not self.ready or time.monotonic() < self.next_check:
            return
        self.next_check = time.monotonic() + 0.5
        active = (self.prop(self.root, "_NET_ACTIVE_WINDOW") or [0])[0]
        if active and active == self.game_window:
            # Leave full-screen and user-requested game modes alone after initial sizing.
            return
        if self.is_game(active):
            if self.set_size(GAME_SIZE):
                self.resize_client(self.d, active, 0, 0, *GAME_SIZE)
                self.x.sync(self.d, 0)
                self.game_window = active
        elif self.game_window:
            # Ignore a transient loss of focus during a client/fullscreen switch.
            if not active and self.game_window in (self.prop(self.root, "_NET_CLIENT_LIST") or []):
                return
            if self.set_size(self.base):
                self.game_window = None
