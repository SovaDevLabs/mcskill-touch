#!/bin/sh
# Build the ARM64 Click on Ubuntu with the UBports click tool installed.
set -eu
cd "$(dirname "$0")"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
mkdir "$stage/app"
cp -R app/. "$stage/app/"
cp LICENSE THIRD_PARTY.md "$stage/app/"
find "$stage/app" -type d -name __pycache__ -prune -exec rm -rf -- {} +
find "$stage/app" -type f \( -name '*.pyc' -o -name '.DS_Store' \) -delete
# Restore executable bits even when building from an archive that lost file modes.
chmod 755 "$stage/app/bundle/bin/Xvfb" "$stage/app/bundle/bin/evilwm" \
    "$stage/app/gpu/bin/virgl_test_server" "$stage/app/vendor/launch-vendor.sh"
click build "$stage/app"
