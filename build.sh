#!/bin/sh
# Build the ARM64 Click on Ubuntu with the UBports click tool installed.
set -eu
umask 022
cd "$(dirname "$0")"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
mkdir "$stage/app"
cp -R app/. "$stage/app/"
cp LICENSE THIRD_PARTY.md "$stage/app/"
find "$stage/app" -type d -name __pycache__ -prune -exec rm -rf -- {} +
find "$stage/app" -type f \( -name '*.pyc' -o -name '.DS_Store' \) -delete
# Keep package modes stable across git clones, source archives and host umasks.
find "$stage/app" -type d -exec chmod 755 {} +
find "$stage/app" -type f -exec chmod 644 {} +
chmod 755 "$stage/app/bundle/bin/Xvfb" "$stage/app/bundle/bin/evilwm" \
    "$stage/app/gpu/bin/virgl_test_server" "$stage/app/vendor/launch-vendor.sh" \
    "$stage/app/gpu/lib/display.so" "$stage/app/gpu/lib/libvirglrenderer.so.1" \
    "$stage/app/vendor/build-libs.sh" "$stage/app/gpu/source/build.py"
click build "$stage/app"
