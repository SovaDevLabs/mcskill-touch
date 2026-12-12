"""Pixels and input for the launcher's private X display."""
import ctypes as C
import ctypes.util
import os

I, U, L, P = C.c_int, C.c_uint, C.c_ulong, C.c_void_p
B = C.c_char_p
ref = C.byref


def library(name):
    return C.CDLL(name)


def fn(lib, name, result, *args):
    function = getattr(lib, name)
    function.restype, function.argtypes = result, args
    return function


class Image(C.Structure):
    _fields_ = [
        ("width", I), ("height", I), ("xoffset", I), ("format", I),
        ("data", P), ("byte_order", I), ("bitmap_unit", I),
        ("bitmap_bit_order", I), ("bitmap_pad", I), ("depth", I),
        ("bytes_per_line", I), ("bits_per_pixel", I),
        ("red_mask", L), ("green_mask", L), ("blue_mask", L),
    ]


class Segment(C.Structure):
    _fields_ = [("shmseg", L), ("shmid", I), ("shmaddr", P), ("readOnly", I)]


class Desktop:
    def __init__(self):
        # The renderer and synthetic input must use the dedicated game display.
        name = os.environ.get("DISPLAY", "")
        if not (name.startswith(":") and name[1:].split('.')[0].isdigit()
                and int(name[1:].split('.')[0]) >= 1):
            raise RuntimeError("Укажите отдельный локальный DISPLAY игры, например :72")
        x = self.x = library("libX11.so.6")
        t = library("libXtst.so.6")
        self.d = fn(x, "XOpenDisplay", P, B)(name.encode())
        if not self.d:
            raise RuntimeError(f"Нет доступа к дисплею игры {name}")
        self.root = fn(x, "XDefaultRootWindow", L, P)(self.d)
        self.screen = fn(x, "XDefaultScreen", I, P)(self.d)
        self.width = fn(x, "XDisplayWidth", I, P, I)(self.d, self.screen)
        self.height = fn(x, "XDisplayHeight", I, P, I)(self.d, self.screen)
        self.visual = fn(x, "XDefaultVisual", P, P, I)(self.d, self.screen)
        self.depth = fn(x, "XDefaultDepth", I, P, I)(self.d, self.screen)
        self.flush = fn(x, "XFlush", I, P)
        self.sync = fn(x, "XSync", I, P, I)
        # A window can disappear between its focus notification and a property
        # request, or RandR can resize while XShm captures. Return the error
        # to this connection without terminating the unrelated host display.
        self._handler = fn(x, "XSetErrorHandler", P, P)
        callback_type = C.CFUNCTYPE(I, P, P)
        self._old_callback = None
        @callback_type
        def private_error(display, event):
            if display != self.d and self._old_callback:
                return self._old_callback(display, event)
            return 0
        self._private_error = private_error
        self._old_handler = self._handler(private_error)
        if self._old_handler:
            self._old_callback = callback_type(self._old_handler)
        self.geometry = fn(x, "XGetGeometry", I, P, L, C.POINTER(L), C.POINTER(I),
                           C.POINTER(I), *[C.POINTER(U)] * 4)
        self.get_image = fn(x, "XGetImage", C.POINTER(Image), P, L, I, I, U, U, L, I)
        self.destroy_image = fn(x, "XDestroyImage", I, C.POINTER(Image))
        self.close_display = fn(x, "XCloseDisplay", I, P)
        ext_values = [I() for _ in range(4)]
        if not fn(t, "XTestQueryExtension", I, P, *[C.POINTER(I)] * 4)(
                self.d, *(ref(v) for v in ext_values)):
            raise RuntimeError("На дисплее игры отсутствует расширение XTEST")
        self.fake_key = fn(t, "XTestFakeKeyEvent", I, P, U, I, L)
        self.fake_button = fn(t, "XTestFakeButtonEvent", I, P, U, I, L)
        self.fake_move = fn(t, "XTestFakeMotionEvent", I, P, I, I, I, L)
        self.fake_relative = fn(t, "XTestFakeRelativeMotionEvent", I, P, I, I, L)
        self.to_symbol = fn(x, "XStringToKeysym", L, B)
        self.to_code = fn(x, "XKeysymToKeycode", C.c_ubyte, P, L)
        self.by_level = fn(x, "XkbKeycodeToKeysym", L, P, C.c_ubyte, I, I)
        self.change_keys = fn(x, "XChangeKeyboardMapping", I, P, I, I, C.POINTER(L), I)
        self.keymap = {}
        self.spare = self._empty_codes()
        self.shift_code = self.to_code(self.d, self.to_symbol(b"Shift_L"))
        self.held = {}
        self.image = None
        self.segment = None
        self.shm = False
        self.shared_allowed = not os.getenv("MCSKILL_DISABLE_XSHM")
        if self.shared_allowed:
            self._open_shared_image()
        self.modes = None
        if not os.getenv("MCSKILL_DISABLE_GAME_RESIZE"):
            from game_display import GameDisplay
            try:
                self.modes = GameDisplay(self)
            except (OSError, AttributeError):
                pass

        self.damage = None
        try:
            damage_lib = library("libXdamage.so.1")
            event_base, error_base = I(), I()
            exists = fn(damage_lib, "XDamageQueryExtension", I, P, C.POINTER(I), C.POINTER(I))
            if exists(self.d, ref(event_base), ref(error_base)):
                self.damage_type = event_base.value
                self.check_event = fn(x, "XCheckTypedEvent", I, P, I, P)
                self.event = (L * 24)()
                self.subtract_damage = fn(damage_lib, "XDamageSubtract", None, P, L, L, L)
                self.damage = fn(damage_lib, "XDamageCreate", L, P, L, I)(self.d, self.root, 3)
                self.first_frame = True
        except (AttributeError, OSError):
            pass

    def needs_frame(self):
        if self.modes:
            self.modes.poll()
        if not self.damage:
            return True
        # The application's private Xvfb has one shared root pixmap. Damage
        # on visible child windows (including GLX swaps) reaches this drawable.
        changed = self.first_frame or self._root_size() != (self.width, self.height)
        self.first_frame = False
        while self.check_event(self.d, self.damage_type, ref(self.event)):
            changed = True
        if changed:
            # Rearm before capture so a concurrent repaint remains pending.
            self.subtract_damage(self.d, self.damage, 0, 0)
            self.flush(self.d)
        return changed

    def _empty_codes(self):
        low, high, stride = I(), I(), I()
        fn(self.x, "XDisplayKeycodes", I, P, C.POINTER(I), C.POINTER(I))(
            self.d, ref(low), ref(high))
        count = high.value - low.value + 1
        table = fn(self.x, "XGetKeyboardMapping", C.POINTER(L), P, C.c_ubyte, I, C.POINTER(I))(
            self.d, low.value, count, ref(stride))
        if not table:
            return []
        # Xvfb's evdev map exposes only ~19 empty keycodes. Reserve otherwise
        # unused multimedia keys as well for a complete Cyrillic touch keyboard.
        # This map belongs solely to the private game server.
        media, empty = [], []
        for i in range(count):
            values = [table[i * stride.value + k] for k in range(stride.value)]
            if not any(values):
                empty.append(low.value + i)
            elif all(not sym or (sym & 0xffffff00) == 0x1008ff00 for sym in values):
                media.append(low.value + i)
        codes = media + empty
        fn(self.x, "XFree", I, P)(table)
        return codes

    def _open_shared_image(self):
        try:
            self.ext = e = library("libXext.so.6")
            self.c = c = C.CDLL(None, use_errno=True)
            if not fn(e, "XShmQueryExtension", I, P)(self.d):
                return
            self.shm_get = fn(e, "XShmGetImage", I, P, L, C.POINTER(Image), I, I, L)
            self.shm_detach = fn(e, "XShmDetach", I, P, C.POINTER(Segment))
            self.shmdt = fn(c, "shmdt", I, P)
            seg = Segment()
            img = fn(e, "XShmCreateImage", C.POINTER(Image), P, P, U, I, P, C.POINTER(Segment), U, U)(
                self.d, self.visual, self.depth, 2, None, ref(seg), self.width, self.height)
            if not img:
                return
            size = img.contents.bytes_per_line * img.contents.height
            seg.shmid = fn(c, "shmget", I, I, C.c_size_t, I)(0, size, 0o1000 | 0o600)
            if seg.shmid < 0:
                self.destroy_image(img)
                return
            seg.shmaddr = fn(c, "shmat", P, I, P, I)(seg.shmid, None, 0)
            remove = fn(c, "shmctl", I, I, I, P)
            if seg.shmaddr == C.c_void_p(-1).value:
                remove(seg.shmid, 0, None)
                self.destroy_image(img)
                return
            img.contents.data = seg.shmaddr
            errors = []

            @C.CFUNCTYPE(I, P, P)
            def on_error(display, event):
                errors.append(True)
                return 0

            handler = fn(self.x, "XSetErrorHandler", P, P)
            self.sync(self.d, 0)
            old_handler = handler(on_error)
            try:
                attached = fn(e, "XShmAttach", I, P, C.POINTER(Segment))(self.d, ref(seg))
                self.sync(self.d, 0)
            finally:
                handler(old_handler)
                remove(seg.shmid, 0, None)
            if not attached or errors:
                self.destroy_image(img)
                self.shmdt(seg.shmaddr)
                return
            self.image, self.segment, self.shm = img, seg, True
        except (AttributeError, OSError):
            # Servers with disabled SysV shared memory use standard X11 image transfer.
            return

    def _free_image(self):
        if self.shm:
            self.shm_detach(self.d, ref(self.segment))
            self.sync(self.d, 0)
        if self.image:
            self.destroy_image(self.image)
        if self.shm:
            self.shmdt(self.segment.shmaddr)
        self.shm, self.image, self.segment = False, None, None

    def _root_size(self):
        root, x, y = L(), I(), I()
        w, h, border, depth = U(), U(), U(), U()
        if not self.geometry(self.d, self.root, ref(root), ref(x), ref(y), ref(w),
                             ref(h), ref(border), ref(depth)):
            raise RuntimeError("Дисплей игры недоступен")
        return w.value, h.value

    def frame(self):
        if self.modes:
            self.modes.poll()
        # Query the drawable itself. XDisplayWidth is cached by Xlib and may
        # still describe the old size until the event queue is drained.
        for _ in range(2):
            size = self._root_size()
            if size != (self.width, self.height):
                self._free_image()
                self.width, self.height = size
                if self.shared_allowed:
                    self._open_shared_image()
            if self.shm:
                if self.shm_get(self.d, self.root, self.image, 0, 0, L(-1)):
                    break
            else:
                if self.image:
                    self.destroy_image(self.image)
                self.image = self.get_image(self.d, self.root, 0, 0, self.width, self.height, L(-1), 2)
                if self.image:
                    break
        else:
            raise RuntimeError("Не удалось получить экран игры")
        img = self.image.contents
        if (img.bits_per_pixel, img.byte_order, img.red_mask, img.green_mask, img.blue_mask) != (
                32, 0, 0xff0000, 0xff00, 0xff):
            raise RuntimeError("Запустите Xvfb с глубиной 24 и TrueColor")
        return img.data, img.bytes_per_line

    def point(self, x, y):
        self.fake_move(self.d, self.screen, max(0, min(self.width - 1, round(x))),
                       max(0, min(self.height - 1, round(y))), 0)
        self.flush(self.d)

    def relative(self, dx, dy):
        if dx or dy:
            self.fake_relative(self.d, round(dx), round(dy), 0)
            self.flush(self.d)

    def binding(self, name):
        if name.startswith("mouse:"):
            return ("button", int(name.split(":")[1]))
        symbol = self.to_symbol(name.encode())
        if not symbol and len(name) == 1:
            val = ord(name)
            symbol = val if val < 256 else 0x01000000 | val
        code = self.to_code(self.d, symbol) if symbol else 0
        if code:
            return ("key", code)
        return None

    def hold(self, owner, names):
        keys = set(filter(None, (self.binding(k) for k in names)))
        self._switch(owner, keys)

    def _switch(self, owner, keys):
        old = set().union(*self.held.values())
        if keys:
            self.held[owner] = keys
        else:
            self.held.pop(owner, None)
        new = set().union(*self.held.values())
        for selected, down in ((old - new, False), (new - old, True)):
            for kind, code in selected:
                f = self.fake_button if kind == "button" else self.fake_key
                f(self.d, code, down, 0)
        self.flush(self.d)

    def tap(self, name):
        self.hold("tap", [name])
        self.hold("tap", [])

    def type_char(self, char):
        symbol = ord(char) if ord(char) < 256 else 0x01000000 | ord(char)
        if char not in self.keymap:
            code = self.to_code(self.d, symbol)
            if code and self.by_level(self.d, code, 0, 0) == symbol:
                shift = False
            elif code and self.by_level(self.d, code, 0, 1) == symbol:
                shift = True
            elif self.spare:
                code, shift = self.spare.pop(), False
                # Keep lower/upper case on the same scan code, using normal
                # Shift semantics for clients that translate events via XKB.
                lower, upper = char.lower(), char.upper()
                if len(lower) == len(upper) == 1 and lower != upper:
                    lo, hi = ord(lower), ord(upper)
                    lo = lo if lo < 256 else 0x01000000 | lo
                    hi = hi if hi < 256 else 0x01000000 | hi
                    pair = (L * 2)(lo, hi)
                    self.keymap[lower], self.keymap[upper] = (code, False), (code, True)
                    shift = char == upper
                else:
                    pair = (L * 2)(symbol, symbol)
                self.change_keys(self.d, code, 2, pair, 1)
            else:
                return False
            self.keymap[char] = code, shift
        code, shift = self.keymap[char]
        if shift:
            self._switch("osk-shift", {("key", self.shift_code)})
        self._switch("osk-char", {("key", code)})
        self._switch("osk-char", set())
        if shift:
            self._switch("osk-shift", set())
        return True

    def release(self):
        for owner in list(self.held):
            self._switch(owner, set())

    def close(self):
        self.release()
        if self.modes and self.modes.game_window:
            self.modes.set_size(self.modes.base)
        self._free_image()
        self.close_display(self.d)
        self._handler(self._old_handler)
