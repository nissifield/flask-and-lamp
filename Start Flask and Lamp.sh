#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="$PATH:$HOME/.local/bin"
if ! command -v python3 >/dev/null; then
    echo 'Python 3 is required. Ask a helper to follow docs/ubuntu-setup.md.'
    exit 1
fi
exec python3 -B classroom/wizard.py "$@"
