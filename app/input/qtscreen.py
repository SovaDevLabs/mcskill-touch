"""Send the private X11 framebuffer into QtQuick in memory via PyOtherSide."""
import ctypes
from pathlib import Path
from threading import RLock

import pyotherside
from gpu.bridge import get_mode, set_mode
from controls import Controls
from xdesktop import Desktop

lock = RLock()
desktop = controls = last_state = opaque = None
frame_size = None
mode_file = Path.home() / ".local/share/mcskill-touch.sovadev/graphics-mode"


def start():
    global desktop, controls, opaque
    with lock:
        if desktop is None:
            desktop = Desktop()
            controls = Controls(desktop)
            opaque = b"\xff" * (desktop.width * desktop.height)
        pyotherside.set_image_provider(frame)
        return state()


def has_window():
    with lock:
        if desktop is None:
            return False
        return desktop.modes is None or bool(desktop.modes.prop(desktop.root, "_NET_CLIENT_LIST"))


def renderer_mode():
    return get_mode(mode_file)


def choose_renderer(mode):
    set_mode(mode_file, mode)
    return get_mode(mode_file)


def needs_frame():
    with lock:
        return desktop.needs_frame()


def frame(_id, _size):
    global frame_size, opaque
    with lock:
        previous_game = getattr(desktop.modes, 'game_window', None)
        addr, stride = desktop.frame()
        left_game = previous_game and not getattr(desktop.modes, 'game_window', None)
        if left_game:
            controls.release()
            controls.game = controls.keyboard = False
            controls.cursor = None
            pyotherside.send('cursor', [])
        if stride != desktop.width * 4:
            raise ValueError('Неподдерживаемый формат строки X11')
        size = desktop.width, desktop.height
        if size != frame_size or left_game:
            frame_size = size
            opaque = b"\xff" * (desktop.width * desktop.height)
            layout = state()
            if layout is not None:
                pyotherside.send('layout', layout)
        data = (ctypes.c_ubyte * (stride * desktop.height)).from_address(addr)
        pixels = bytearray(data)
        # XRGB leaves byte 3 undefined. Mali samples it when uploading RGB32.
        pixels[3::4] = opaque
        return pixels, (desktop.width, desktop.height), pyotherside.format_rgb32


def state():
    global last_state
    pressed = {action for action, _, _ in controls.touches.values()}
    signature = (controls.keyboard, controls.game, controls.layout, controls.shift, frozenset(pressed), controls.notice, desktop.width, desktop.height)
    if signature == last_state:
        return None
    last_state = signature
    keys = [dict(x=k.x, y=k.y, w=k.w, h=k.h, title=k.title, action=k.action,
                 active=k.action in pressed or (k.action == 'shift' and controls.shift))
            for k in controls.toolbar() + controls.buttons()]
    return dict(keys=keys, game=controls.game, keyboard=controls.keyboard, viewport=list(controls.viewport()), notice=controls.notice)


def touch(kind, points):
    with lock:
        cursor = controls.cursor
        for owner, x, y, button in points:
            if kind == 'down':
                controls.down(owner, x, y, button)
            elif kind == 'move':
                controls.motion(owner, x, y)
            elif kind == 'up':
                controls.up(owner)
        if cursor != controls.cursor:
            pyotherside.send('cursor', list(controls.cursor) if controls.cursor else [])
        return state()


def release():
    with lock:
        if controls is not None:
            controls.release()
            return state()


def wheel(direction):
    with lock:
        desktop.tap('mouse:4' if direction > 0 else 'mouse:5')


def key(code, text, down, repeat):
    with lock:
        if code in (0x01000038, 0x01000039):  # F9 / F10
            if down and not repeat:
                (controls.toggle_keyboard if code == 0x01000038 else controls.toggle_mode)()
            return state()
        if repeat:
            return None
        special = {0x01000000:'Escape', 0x01000001:'Tab', 0x01000003:'BackSpace',
                   0x01000004:'Return', 0x01000005:'KP_Enter', 0x01000006:'Insert',
                   0x01000007:'Delete', 0x01000010:'Home', 0x01000011:'End', 0x01000012:'Left',
                   0x01000013:'Up', 0x01000014:'Right', 0x01000015:'Down', 0x01000016:'Page_Up',
                   0x01000017:'Page_Down', 0x01000020:'Shift_L', 0x01000021:'Control_L',
                   0x01000022:'Super_L', 0x01000023:'Alt_L', 0x20:'space'}
        name = special.get(code)
        if 0x01000030 <= code <= 0x01000052:
            name = 'F' + str(code - 0x01000030 + 1)
        if name is None and 33 <= code <= 126:
            name = chr(code).lower()
        if name:
            desktop.hold(('key',code), [name] if down else [])
        elif down and len(text) == 1 and text.isprintable():
            desktop.type_char(text)
        return None
