#!/bin/sh
# Build-time refresh of the Noble/arm64 libraries missing on the stock phone.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$here/lib" "$here/licenses"
fetch() {
    component=$1 package=$2 sha=$3 soname=$4
    url="https://ports.ubuntu.com/ubuntu-ports/pool/$component"
    curl --fail --location --silent --show-error --retry 2 "$url" -o "$tmp/package.deb"
    python3 - "$tmp/package.deb" "$sha" <<'PY'
import hashlib, pathlib, sys
if hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest() != sys.argv[2]:
    sys.exit('Ubuntu package checksum mismatch')
PY
    if command -v dpkg-deb >/dev/null; then
        dpkg-deb -x "$tmp/package.deb" "$tmp"
    else
        ar p "$tmp/package.deb" data.tar.zst > "$tmp/data.tar.zst"
        tar xf "$tmp/data.tar.zst" -C "$tmp"
    fi
    cp -L "$tmp/usr/lib/aarch64-linux-gnu/$soname" "$here/lib/$soname"
    cp "$tmp/usr/share/doc/$package/copyright" "$here/licenses/$package.txt"
}
fetch main/libg/libglvnd/libopengl0_1.7.0-1build1_arm64.deb libopengl0 85227472e62fe06c64dd9574a3fc1bc075dd7fc4bed157f9cc92d97bc5261cee libOpenGL.so.0
fetch universe/x/xcb-util-cursor/libxcb-cursor0_0.1.4-1build1_arm64.deb libxcb-cursor0 3f46f48bc0ff4fd6cd566541cd047cc9e5c0afd5d4fb24eb4f07e53f1d0e2e50 libxcb-cursor.so.0
