#!/bin/sh
# Opens the play window, as Play.cmd does on Windows. `python3 engine/gm.py shortcut` adds it to the menu.
exec python3 "$(dirname "$(readlink -f "$0")")/engine/gm.py" play "$@"
