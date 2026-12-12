"""Run McSkill in its own local X display and present it on the phone."""
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

import mobile_profile
from gpu import bridge

APP = Path(__file__).resolve().parent
REAL_HOME = Path.home()
DATA = REAL_HOME / ".local/share/mcskill-touch.sovadev"
HOME = DATA / "home"
BINARY = DATA / "vendor/McSkill-aarch64"
URL = "https://mcskill.net/upd/McSkill-aarch64"
HASH = "91c3e5f3a41a7bb749843e0dfdd235288a82c3ab413df85fe43724c488c539c8"
SIZE = 54131944

class Closed(Exception):
    pass

def stop(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

class Notice:
    def __init__(self, path):
        self.path = path
        self.process = None

    def show(self, title, detail="", progress=0, error=False):
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(dict(title=title, detail=detail, progress=progress, error=error)))
        temporary.replace(self.path)
        if self.process is None or self.process.poll() is not None:
            view = self.path.with_name("Notice.qml")
            shutil.copyfile(APP / "Notice.qml", view)
            self.process = subprocess.Popen(["qmlscene", str(view)],
                env=dict(os.environ, QML_XHR_ALLOW_FILE_READ="1"))
    def close(self):
        stop(self.process)
        self.process = None

def download(notice):
    BINARY.parent.mkdir(parents=True, exist_ok=True)
    if BINARY.is_file() and BINARY.stat().st_size == SIZE:
        with BINARY.open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() == HASH:
                return
    notice.show("Загрузка лаунчера", "mcskill.net · Linux ARM64")
    tmp = BINARY.with_suffix(".part")
    try:
        check = hashlib.sha256()
        size = 0
        request = urllib.request.Request(URL, headers={"User-Agent": "McSkillTouch/0.4.2-prealpha.1 (Ubuntu Touch; aarch64)"})
        with urllib.request.urlopen(request, timeout=30) as source, tmp.open("wb") as target:
            for chunk in iter(lambda: source.read(256 * 1024), b""):
                if notice.process.poll() is not None:
                    raise Closed
                size += len(chunk)
                if size > SIZE:
                    raise RuntimeError("McSkill обновил дистрибутив. Нужна сборка порта с новой контрольной суммой.")
                target.write(chunk)
                check.update(chunk)
                notice.show("Загрузка лаунчера", f"{size / 1048576:.1f} из {SIZE / 1048576:.1f} МиБ · mcskill.net", size / SIZE)
        if check.hexdigest() != HASH or size != SIZE:
            raise RuntimeError("Контрольная сумма лаунчера отличается. Проверьте обновление порта и повторите загрузку.")
        tmp.chmod(0o700)
        tmp.replace(BINARY)
    finally:
        tmp.unlink(missing_ok=True)

def xserver(runtime, log):
    bundle = APP / "bundle"
    library = ctypes.CDLL("libX11.so.6")
    library.XOpenDisplay.argtypes = [ctypes.c_char_p]
    library.XOpenDisplay.restype = ctypes.c_void_p
    library.XCloseDisplay.argtypes = [ctypes.c_void_p]
    auth = runtime / "Xauthority"
    os.environ["XAUTHORITY"] = str(auth)
    for number in range(80, 120):
        display = f":{number}"
        if Path(f"/tmp/.X{number}-lock").exists() or Path(f"/tmp/.X11-unix/X{number}").exists():
            continue
        def field(value):
            return struct.pack(">H", len(value)) + value
        auth.write_bytes(struct.pack(">H", 256) + field(socket.gethostname().encode())
                         + field(str(number).encode()) + field(b"MIT-MAGIC-COOKIE-1")
                         + field(secrets.token_bytes(16)))
        env = dict(os.environ, DISPLAY=display, LD_LIBRARY_PATH=str(bundle / "lib"))
        proc = subprocess.Popen([bundle / "bin/Xvfb", display, "-screen", "0", "1280x768x24",
            "-dpi", "96", "-fp", "built-ins", "+extension", "GLX", "-nolisten", "tcp", "-noreset", "-auth", auth], env=env, stderr=log)
        for _ in range(100):
            if proc.poll() is not None:
                break
            connection = library.XOpenDisplay(display.encode())
            if connection:
                library.XCloseDisplay(connection)
                return proc, env
            time.sleep(.05)
        stop(proc)
        if proc.returncode != 1:
            break
    raise RuntimeError("Не удалось открыть отдельный экран X11 для игры.")

def game_environment(env):
    vendor_env = dict(env, HOME=str(HOME), QT_QPA_PLATFORM="xcb", GDK_BACKEND="x11",
        SDL_VIDEODRIVER="x11", LIBGL_ALWAYS_SOFTWARE="1", LP_NUM_THREADS="3")
    for var, directory in [("XDG_DATA_HOME", ".local/share"), ("XDG_CONFIG_HOME", ".config"),
                           ("XDG_CACHE_HOME", ".cache"), ("XDG_STATE_HOME", ".local/state")]:
        path = HOME / directory
        path.mkdir(parents=True, exist_ok=True)
        vendor_env[var] = str(path)
    vendor_env["JAVA_TOOL_OPTIONS"] = "-Duser.home=" + str(HOME)
    for key in ["QT_IM_MODULE","QT_QPA_PLATFORMTHEME","UBUNTU_MENUPROXY"]:
        vendor_env.pop(key, None)
    return vendor_env

def children(pid):
    try:
        direct = Path(f"/proc/{pid}/task/{pid}/children").read_text().split()
    except (FileNotFoundError, ProcessLookupError):
        return []
    return [int(p) for p in direct] + [kid for p in direct for kid in children(p)]

def close_vendor(vendor):
    if vendor is not None and vendor.poll() is None:
        for pid in reversed(children(vendor.pid)):
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        try:
            vendor.wait(timeout=3)
        except subprocess.TimeoutExpired:
            for pid in reversed(children(vendor.pid)):
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            stop(vendor)

def launch(runtime, log, notice):
    x = wm = vendor = screen = renderer = None
    try:
        x, env = xserver(runtime, log)
        wm = subprocess.Popen([APP / "bundle/bin/evilwm", "--fn", "fixed", "--bw", "0", "--numvdesks", "1"], env=env, stderr=log)
        screen_env = dict(env, QT_QPA_PLATFORM="ubuntumirclient")
        clients = HOME / "McSkill/clients"
        prefs = DATA / "configured-clients.json"
        configured = set(json.loads(prefs.read_text())) if prefs.exists() else set()
        def configure_clients():
            before = len(configured)
            mobile_profile.apply(clients, configured)
            if len(configured) != before:
                temp = prefs.with_suffix(".tmp")
                temp.write_text(json.dumps(sorted(configured)))
                temp.replace(prefs)
        configure_clients()
        renderer, vendor_env = bridge.prepare(runtime, game_environment(env), log, DATA / "graphics-mode")
        vendor = subprocess.Popen([sys.executable, APP / "vendor-session.py", APP / "vendor/launch-vendor.sh", BINARY],
            env=vendor_env, cwd=HOME, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        notice.close()
        screen = subprocess.Popen(["qmlscene", "-qt=qt5", APP / "input/Viewer.qml"], env=screen_env, stderr=log)
        next_check = time.monotonic()
        while screen.poll() is None and vendor.poll() is None:
            if time.monotonic() >= next_check:
                configure_clients()
                next_check = time.monotonic() + 2
            if wm.poll() is not None or x.poll() is not None:
                raise RuntimeError("Завершился графический сервер. Подробности в session.log.")
            time.sleep(.25)
        if screen.poll() not in (None, 0):
            raise RuntimeError("Не удалось отобразить окно Ubuntu Touch. Подробности в session.log.")
        if vendor.poll() not in (None, 0):
            raise RuntimeError("McSkill завершился с ошибкой. Проверьте журналы в home/McSkill/logs.")
    finally:
        stop(screen)
        close_vendor(vendor)
        bridge.stop(renderer)
        stop(wm)
        stop(x)

def main():
    os.umask(0o077)
    DATA.mkdir(parents=True, exist_ok=True)
    HOME.mkdir(exist_ok=True)
    lock = (DATA / "session.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    def closed(*_):
        raise Closed
    signal.signal(signal.SIGTERM, closed)
    signal.signal(signal.SIGINT, closed)
    with tempfile.TemporaryDirectory(prefix="mcskill-touch-", dir=os.environ.get("XDG_RUNTIME_DIR")) as base:
        runtime = Path(base)
        notice = Notice(runtime / "notice.json")
        try:
            download(notice)
            with (DATA / "session.log").open("w") as log:
                launch(runtime, log, notice)
        except Closed:
            pass
        except Exception as exc:
            notice.show("Не удалось запустить McSkill", str(exc), error=True)
            notice.process.wait()
        finally:
            notice.close()

if __name__ == "__main__":
    main()
