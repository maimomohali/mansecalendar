#!/bin/bash
# Only install Python on a disposable GitHub-hosted Mac. Developers install
# the signed universal2 package from python.org themselves.
set -euo pipefail
[[ "$(uname -s)" == Darwin && "${GITHUB_ACTIONS:-}" == true &&
   "${RUNNER_ENVIRONMENT:-}" == github-hosted ]] || {
    echo 'For GitHub-hosted macOS CI only.' >&2
    exit 1
}
pkg="$RUNNER_TEMP/python-3.14.11-macos11.pkg"
curl --fail --silent --show-error --location --retry 3 --proto '=https' \
    https://www.python.org/ftp/python/3.14.11/python-3.14.11-macos11.pkg -o "$pkg"
sha256=ce89b7aaf6567e80fb08ff2e99626c5779ebf40cba81bcae477060a4b7eefbf9
printf '%s  %s\n' "$sha256" "$pkg" | shasum -a 256 --check
pkgutil --check-signature "$pkg" | grep 'Developer ID Installer: Python Software Foundation'
sudo -n /usr/sbin/installer -pkg "$pkg" -target /
