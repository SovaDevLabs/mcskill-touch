#!/usr/bin/env python3
"""Build for GNU/Linux ARM64, using the port's signed Ubuntu snapshot reader."""
import argparse
import importlib.util
import io
from pathlib import Path
import subprocess
import tarfile
import tempfile

PACKAGES = (
    ("universe", "virgl-server", "a20929f375457712f63ceff29c4524f7d8b3b8bf433614d45cb059b0c538ba49",
     "./usr/bin/virgl_test_server", "bin/virgl_test_server"),
    ("main", "libvirglrenderer1", "fd4a2b0af67f2a868e96615f000823b54f0151d7f519e2927961d17397b8efe5",
     "./usr/lib/aarch64-linux-gnu/libvirglrenderer.so.1.8.8", "lib/libvirglrenderer.so.1"),
)
here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--display-builder", required=True, type=Path, help="Path to fetch-display.py")
parser.add_argument("--keyring", type=Path, default=Path("/usr/share/keyrings/ubuntu-archive-keyring.gpg"))
parser.add_argument("--destination", type=Path, default=here.parent)
parser.add_argument("--clang", default="clang")
parser.add_argument("--lld", default="ld.lld", help="Path to ld.lld or a generic lld driver")
opts = parser.parse_args()
spec = importlib.util.spec_from_file_location("archive", opts.display_builder)
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)
with tempfile.TemporaryDirectory() as working:
    for component, name, digest, member, output in PACKAGES:
        archive.INDEX = f"{component}/binary-arm64/Packages.xz"
        deb = Path(working, "package.deb")
        deb.write_bytes(archive.verified_deb(opts.keyring.resolve(strict=True), "noble", name, "1.0.0-1ubuntu2", digest))
        packed = subprocess.check_output(["ar", "p", str(deb), "data.tar.zst"])
        raw = subprocess.check_output(["zstd", "-qdc"], input=packed)
        with tarfile.open(fileobj=io.BytesIO(raw)) as data:
            for src, dst, mode in [(member, output, 0o755),
                                   (f"./usr/share/doc/{name}/copyright", f"licenses/{name}.txt", 0o644)]:
                target = opts.destination / dst
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data.extractfile(src).read())
                target.chmod(mode)
    obj = Path(working, "display.o")
    subprocess.run([opts.clang, "--target=aarch64-linux-gnu", "-O2", "-fPIC", "-c", str(here/"display.c"), "-o", str(obj)], check=True)
    linker = [opts.lld, "-flavor", "gnu"] if Path(opts.lld).name == "lld" else [opts.lld]
    subprocess.run(linker + ["-shared", str(obj), "-o", str(opts.destination / "lib/display.so")], check=True)
