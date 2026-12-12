#!/usr/bin/env python3
"""Stage Xvfb and evilwm for Ubuntu Touch Noble arm64 from Canonical's signed archive."""
import argparse
import hashlib
import io
import lzma
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen

SNAPSHOT = "https://snapshot.ubuntu.com/ubuntu/20261212T000000Z"
PACKAGES = (
    ("noble-updates", "xvfb", "2:21.1.12-1ubuntu1.9", "Xvfb", "15827310fc6f356ba8259b102301f5417264f742a9abf3bd7f3487dc1c5ad42c"),
    ("noble", "evilwm", "1.4.2-1", "evilwm", "0437ee76635f797a0eacab3f9a3068a11a63ab3f97c1684ba7c971ef1a9692c4"),
)
INDEX = "universe/binary-arm64/Packages.xz"

def download(url):
    with urlopen(f"{SNAPSHOT}/{url}", timeout=90) as response:
        return response.read()

def verify(data, expected, description):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Incorrect SHA-256 for {description}")
    return data

def verified_deb(keyring, suite, name, version, digest):
    signed = download(f"dists/{suite}/InRelease")
    with tempfile.TemporaryDirectory() as working:
        incoming = Path(working, "InRelease")
        incoming.write_bytes(signed)
        subprocess.run(["gpgv", "--keyring", str(keyring), str(incoming)], check=True)
        release = signed.decode().split("-----BEGIN PGP SIGNATURE-----", 1)[0]
    hashes = release.split("\nSHA256:\n", 1)[1].split("\nSHA", 1)[0]
    index_sha = next(h for h, size, path in (line.split() for line in hashes.splitlines() if line.startswith(" ")) if path == INDEX)
    index = lzma.decompress(verify(download(f"dists/{suite}/{INDEX}"), index_sha, INDEX))
    for record in index.decode().split("\n\n"):
        fields = dict(re.findall(r"^([A-Za-z0-9-]+): (.*)$", record, re.MULTILINE))
        if fields.get("Package") == name and fields.get("Version") == version and fields.get("Architecture") == "arm64":
            if fields["SHA256"] != digest or not fields["Filename"].startswith("pool/"):
                raise ValueError(f"Signed record for {name} differs from the locked package")
            return verify(download(fields["Filename"]), digest, name)
    raise ValueError(f"Missing package {name}={version} in {suite}")

def stage_deb(blob, name, executable, dest):
    with tempfile.TemporaryDirectory() as working:
        deb = Path(working, "package.deb")
        deb.write_bytes(blob)
        packed = subprocess.check_output(["ar", "p", str(deb), "data.tar.zst"])
    raw = subprocess.check_output(["zstd", "-qdc"], input=packed)
    files = [
        (f"./usr/bin/{executable}", dest / "bin" / executable, 0o755),
        (f"./usr/share/doc/{name}/copyright", dest / "share" / "doc" / name / "copyright", 0o644),
    ]
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for member, output, mode in files:
            output.parent.mkdir(parents=True, exist_ok=True)
            data = archive.extractfile(member).read()
            output.write_bytes(data)
            output.chmod(mode)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--keyring", type=Path, default=Path("/usr/share/keyrings/ubuntu-archive-keyring.gpg"),
                        help="Trusted ubuntu-archive-keyring.gpg from the Ubuntu SDK or phone")
    opts = parser.parse_args()
    for suite, name, version, executable, digest in PACKAGES:
        blob = verified_deb(opts.keyring.resolve(strict=True), suite, name, version, digest)
        stage_deb(blob, name, executable, opts.destination)
        print(f"Installed {name} {version}")

if __name__ == "__main__":
    main()
