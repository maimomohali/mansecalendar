#!/bin/bash
# Double-click in Finder or run bash packaging/macos/build.command.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
unset PYTHONHOME PYTHONPATH TCL_LIBRARY TK_LIBRARY TCLLIBPATH
base=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14
if [[ "$(uname -s)" != Darwin || ! -x "$base" ]] ||
   ! "$base" -I -c 'import sys; sys.exit(sys.version_info[:3] != (3, 14, 11))'; then
    echo '공식 macOS용 Python 3.14.11을 설치하세요. Install Python 3.14.11 for macOS.' >&2
    echo 'https://www.python.org/downloads/release/python-31411/' >&2
    exit 1
fi
if [[ $# -gt 1 || ( $# -eq 1 && "$1" != --prepare && "$1" != --ci-records ) ]]; then
    echo 'Usage: bash packaging/macos/build.command [--prepare]' >&2
    exit 2
fi
venv=.venv-macos
if [[ -L "$venv" || ( -e "$venv" && ! -f "$venv/.momo-build" ) ]]; then
    echo 'Check .venv-macos before building. An unrelated folder or link was found.' >&2
    exit 1
fi
if [[ ! -e "$venv" ]]; then
    "$base" -I -m venv "$venv"
    touch "$venv/.momo-build"
fi
py="$venv/bin/python"
"$py" -I -m pip --isolated --disable-pip-version-check install --only-binary=:all: \
    --require-hashes -r packaging/macos/requirements.txt
"$py" -I -m pip --isolated --disable-pip-version-check check
[[ "${1:-}" != --prepare ]] || exit 0
echo '앱과 디스크 이미지를 만듭니다. Building the app and disk image…'
"$py" -I -B packaging/macos/build.py "$@"
