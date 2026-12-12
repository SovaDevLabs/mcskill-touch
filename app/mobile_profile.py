"""Apply the phone's initial graphics settings once per freshly installed client."""
import os

DEFAULTS = {
    "renderDistance": "4", "simulationDistance": "5", "graphicsMode": "0",
    "renderClouds": "false", "enableVsync": "false", "maxFps": "30",
    "mipmapLevels": "0", "particles": "2", "entityShadows": "false",
    "rawMouseInput": "false", "biomeBlendRadius": "0",
}

def apply(clients, remembered):
    if not clients.is_dir():
        return
    for opts in clients.glob("*/options.txt"):
        if opts.parent.name in remembered or opts.is_symlink() or opts.stat().st_size == 0:
            continue
        old = opts.read_bytes()
        if not old.endswith(b"\n") or b"renderDistance:" not in old:
            continue
        # Each pack has a different options schema. Preserve unknown settings.
        changed = []
        for line in old.splitlines(keepends=True):
            raw, sep, value = line.partition(b":")
            key = raw.decode("ascii", "ignore")
            if sep and key in DEFAULTS:
                line = raw + sep + DEFAULTS[key].encode() + (b"\r\n" if line.endswith(b"\r\n") else b"\n")
            changed.append(line)
        if opts.read_bytes() != old:
            continue
        temporary = opts.with_suffix(".touch-tmp")
        temporary.write_bytes(b"".join(changed))
        os.replace(temporary, opts)
        remembered.add(opts.parent.name)
