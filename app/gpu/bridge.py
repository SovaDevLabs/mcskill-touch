"""Initialize the game renderer and fall back when a device fails the GPU draw test."""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
MODES = ("auto", "software")

def set_mode(path, mode):
    if mode not in MODES:
        raise ValueError(f"Unknown renderer mode {mode}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        f.write(mode + "\n")
    os.replace(f.name, path)

def get_mode(path):
    try:
        return "auto" if Path(path).read_text().strip() == "auto" else "software"
    except FileNotFoundError:
        return "auto"

def stop(server):
    if server is None:
        return
    try:
        os.killpg(server.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        server.wait(timeout=2)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(server.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        server.wait()

def prepare(runtime, env, log, mode_file):
    software = dict(env, LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe")
    for key in ("VTEST_SOCKET_NAME", "MESA_GL_VERSION_OVERRIDE", "MESA_GLSL_VERSION_OVERRIDE", "MESA_EXTENSION_OVERRIDE"):
        software.pop(key, None)
    if get_mode(mode_file) != "auto":
        print("Renderer: llvmpipe (selected)", file=log, flush=True)
        return None, software
    runtime = Path(runtime)
    if runtime.stat().st_uid != os.getuid() or runtime.stat().st_mode & 0o077:
        raise ValueError("The renderer requires a private session directory")
    socket = runtime / "virgl.sock"
    server_env = dict(env, LD_LIBRARY_PATH=str(HERE / "lib"), HYBRIS_EGLPLATFORM="null",
                      __EGL_VENDOR_LIBRARY_FILENAMES="/usr/share/glvnd/egl_vendor.d/10_libhybris.json")
    server_env["LD_PRELOAD"] = ":".join(filter(None, (str(HERE/"lib/display.so"), env.get("LD_PRELOAD"))))
    for key in ("LIBGL_ALWAYS_SOFTWARE", "GALLIUM_DRIVER", "VTEST_SOCKET_NAME", "MESA_GL_VERSION_OVERRIDE",
                "MESA_GLSL_VERSION_OVERRIDE", "MESA_EXTENSION_OVERRIDE"):
        server_env.pop(key, None)
    # VirGL on Mali exposes desktop GL 2.1 by default. Allow the game to request
    # a 3.2 core profile. Lodestone also needs GLSL 400 geometry shaders.
    # Mali leaves 11 guest UBOs per stage after virgl reserves a slot. Mesa
    # hides the extension below 12. Verify the actual mapping and shader read.
    guest = dict(software, GALLIUM_DRIVER="virpipe", VTEST_SOCKET_NAME=str(socket),
                 MESA_GL_VERSION_OVERRIDE="3.3", MESA_GLSL_VERSION_OVERRIDE="400", MESA_EXTENSION_OVERRIDE="GL_ARB_uniform_buffer_object",
                 QT_QUICK_BACKEND="software")
    server = None
    try:
        server = subprocess.Popen([HERE/"bin/virgl_test_server", "--use-egl-surfaceless", "--use-gles",
                                   "--socket-path", socket], env=server_env, stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=log, start_new_session=True)
        end = time.monotonic() + 4
        while not socket.is_socket():
            if server.poll() is not None or time.monotonic() >= end:
                raise RuntimeError("GPU host did not open its socket")
            time.sleep(.04)
        check = subprocess.run([sys.executable, HERE / "selftest.py"], env=guest, text=True,
                               stdout=subprocess.PIPE, stderr=log, timeout=10)
        if check.returncode or server.poll() is not None:
            raise RuntimeError("OpenGL core shader test failed")
        print(f"Renderer: {check.stdout.strip()} (GLSL 400 geometry and UBO mapping/draw verified)", file=log, flush=True)
        return server, guest
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        stop(server)
        print(f"Renderer: llvmpipe (GPU test: {error})", file=log, flush=True)
        return None, software
    except BaseException:
        stop(server)
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Choose the renderer for the next McSkill session")
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("--file", type=Path, default=Path.home() / ".local/share/mcskill-touch.sovadev/graphics-mode")
    args = parser.parse_args()
    set_mode(args.file, args.mode)
