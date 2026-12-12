"""Controls in the virtual 960 x 540 landscape canvas."""
from dataclasses import dataclass

W, H = 960, 540


@dataclass
class Control:
    x: int
    y: int
    w: int
    h: int
    title: str
    action: str

    def inside(self, x, y):
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h


class Controls:
    def __init__(self, desktop):
        self.x = desktop
        self.game = False
        self.keyboard = False
        self.shift = False
        self.layout = "EN"
        self.touches = {}
        self.cursor = None
        self.notice = ""

    def viewport(self):
        # Keep every corner of the original launcher accessible below our panel.
        if self.game:
            return 0, 0, W, H
        scale = min(W / self.x.width, (H - 54) / self.x.height)
        width, height = round(self.x.width * scale), round(self.x.height * scale)
        return (W - width) // 2, 54 + (H - 54 - height) // 2, width, height

    def point(self, x, y, clamped=False):
        left, top, width, height = self.viewport()
        if not clamped and not (left <= x < left + width and top <= y < top + height):
            return False
        self.cursor = (max(left, min(left + width - 1, x)),
                       max(top, min(top + height - 1, y)))
        self.x.point((self.cursor[0] - left) * self.x.width / width,
                     (self.cursor[1] - top) * self.x.height / height)
        return True

    def toolbar(self):
        return [
            Control(8, 8, 100, 38, "В меню" if self.game else "В игру", "mode"),
            Control(116, 8, 133, 38, "Скрыть" if self.keyboard else "Клавиатура", "keyboard"),
            Control(257, 8, 60, 38, "Esc", "key:Escape"),
        ]

    def buttons(self):
        if self.keyboard:
            return self.keyboard_buttons()
        if not self.game:
            return [Control(856, 8, 44, 38, "↑", "wheel:4"),
                    Control(908, 8, 44, 38, "↓", "wheel:5")]
        buttons = [
            Control(18, 336, 160, 160, "", "move"),
            Control(696, 296, 101, 63, "Удар", "key:mouse:1"),
            Control(810, 296, 130, 63, "Действие", "key:mouse:3"),
            Control(816, 372, 124, 69, "Прыжок", "key:space"),
            Control(717, 388, 88, 52, "Тише", "key:Shift_L"),
            Control(18, 279, 84, 48, "Бег", "key:Control_L"),
            Control(840, 8, 110, 38, "Рюкзак", "inventory"),
            Control(757, 8, 74, 38, "Чат", "chat"),
        ]
        for n in range(9):
            buttons.append(Control(270 + n * 47, 489, 44, 44, str(n + 1), f"key:{n+1}"))
        return buttons

    def keyboard_buttons(self):
        if self.layout == "#+":
            rows = ["1234567890", "!@#$%^&*()", "[]{}<>/\\|=", "`~;:'\"_,.?+-"]
        elif self.layout == "РУ":
            rows = ["1234567890", "йцукенгшщзхъ", "фывапролджэё", "ячсмитьбю"]
        else:
            rows = ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"]
        keys = []
        for r, row in enumerate(rows):
            step = 860 / len(row)
            for i, char in enumerate(row):
                char = char.upper() if self.shift else char
                keys.append(Control(4 + round(step * i), 252 + r * 55,
                                    int(step) - 3, 52, char, "char:" + char))
        keys.extend([
            Control(866, 252, 90, 52, "←", "repeat:BackSpace"),
            Control(866, 307, 90, 52, "Tab", "key:Tab"),
            Control(866, 362, 90, 52, "Enter", "key:Return"),
            Control(866, 417, 90, 52, "Shift", "shift"),
            Control(4, 475, 90, 56, "EN/РУ", "lang"),
            Control(98, 475, 78, 56, "#+", "punct"),
            Control(180, 475, 494, 56, "Пробел", "char: "),
            Control(678, 475, 60, 56, "←", "key:Left"),
            Control(742, 475, 60, 56, "→", "key:Right"),
            Control(806, 475, 150, 56, "Готово", "keyboard"),
        ])
        return keys

    def release(self):
        self.x.release()
        self.touches.clear()

    def move_keys(self, owner, x, y):
        dx, dy = x - 98, y - 416
        names = []
        if abs(dx) > 24:
            names.append("d" if dx > 0 else "a")
        if abs(dy) > 24:
            names.append("s" if dy > 0 else "w")
        self.x.hold(owner, names)

    def toggle_mode(self):
        self.release()
        self.game = not self.game
        self.keyboard = False
        self.cursor = None

    def toggle_keyboard(self):
        self.release()
        self.keyboard = not self.keyboard
        self.shift = False

    def down(self, owner, x, y, button=1):
        self.up(owner)
        if not (0 <= x < W and 0 <= y < H):
            return
        self.notice = ""
        for control in self.toolbar() + self.buttons():
            if control.inside(x, y):
                action = control.action
                if action == "mode":
                    self.toggle_mode()
                elif action == "keyboard":
                    self.toggle_keyboard()
                elif action == "punct":
                    self.layout = "EN" if self.layout == "#+" else "#+"
                elif action == "lang":
                    self.layout = "РУ" if self.layout == "EN" else "EN"
                elif action == "shift":
                    self.shift = not self.shift
                elif action == "chat":
                    self.x.tap("t")
                    self.game = False
                    self.toggle_keyboard()
                elif action == "inventory":
                    self.release()
                    self.x.tap("e")
                    self.game = False
                elif action.startswith("wheel:"):
                    self.x.tap("mouse:" + action[-1])
                elif action.startswith("char:"):
                    if not self.x.type_char(action[5:]):
                        self.notice = "Символ отсутствует в раскладке X11"
                    self.shift = False
                elif action.startswith("key:") or action.startswith("repeat:"):
                    self.x.hold(owner, [action.split(":", 1)[1]])
                elif action == "move":
                    self.move_keys(owner, x, y)
                self.touches[owner] = (action, x, y)
                return
        if self.keyboard and y >= 248:
            return
        if self.game and not self.keyboard:
            self.touches[owner] = ("look", x, y)
        else:
            if not self.point(x, y):
                return
            self.x.hold(owner, [f"mouse:{button}"])
            self.touches[owner] = ("pointer", x, y)

    def motion(self, owner, x, y):
        if owner not in self.touches:
            return
        action, old_x, old_y = self.touches[owner]
        if action == "move":
            self.move_keys(owner, x, y)
        elif action == "look":
            self.x.relative((x - old_x) * 1.65, (y - old_y) * 1.65)
        elif action == "pointer":
            self.point(x, y, clamped=True)
        self.touches[owner] = (action, x, y)

    def up(self, owner):
        self.touches.pop(owner, None)
        self.x.hold(owner, [])
