#!/bin/sh
# Run inside the selected Ubuntu Touch X11 session. HOME belongs to this app.
set -eu
if [ "$#" -ne 1 ] || [ ! -x "$1" ]; then
    echo 'Укажите путь к исполняемому ARM64-файлу McSkill.' >&2
    exit 64
fi
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${HOME:?Не задан домашний каталог приложения}" "${DISPLAY:?Не задан X11-дисплей}"
export QT_QPA_PLATFORM=xcb
export LD_LIBRARY_PATH="$here/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
# Compose Desktop supports software drawing on devices without desktop GLX.
# java.home and the game library path are still selected by McSkill.
export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:+$JAVA_TOOL_OPTIONS }-Dskiko.renderApi=SOFTWARE"
umask 077
exec "$1"
