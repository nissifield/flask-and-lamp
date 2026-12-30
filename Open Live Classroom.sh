#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! python3 -I -B -c 'import sys, tkinter; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    message='This launcher needs Python 3.10 or newer with Tk. Ask your helper to check docs/live-demo.md.'
    if command -v kdialog >/dev/null; then
        kdialog --error "$message"
    elif command -v zenity >/dev/null; then
        zenity --error --text="$message"
    else
        echo "$message" >&2
    fi
    exit 1
fi
exec python3 -E -s -B classroom/present.py
