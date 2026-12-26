#!/bin/sh
# New Linux or macOS machine: get Python, then open the menu.
# To install without the menu, say what you want: ./setup.sh --with frontend pyright-lsp
set -eu
cd "$(dirname "$0")"
# Debian and Ubuntu leave ensurepip out of Python, and the menu's private environment needs it.
new_enough() { python3 -c 'import ensurepip, sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; }
if ! new_enough; then
    if command -v pacman >/dev/null; then sudo pacman -S --needed --noconfirm python
    elif command -v apt-get >/dev/null; then sudo apt-get update -qq && sudo apt-get install -y python3 python3-venv
    elif command -v dnf >/dev/null; then sudo dnf install -y python3
    elif command -v brew >/dev/null; then brew install python
    fi
    new_enough || { echo "Install Python 3.11 or later, then run this again: https://www.python.org/downloads/" >&2; exit 1; }
fi
[ $# -eq 0 ] && exec python3 kit.py
exec python3 kit.py install "$@"
