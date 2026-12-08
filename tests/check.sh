#!/bin/bash
# Fast checks before the long ISO build. Needs xbps (the void-mklive
# container has it).

set -euo pipefail
cd "$(dirname "$0")/.."

fail=0
bad() { echo "FAIL: $*" >&2; fail=1; }
words() { sed 's/#.*//' "$1" | xargs; }

for script in build.sh postsetup.sh tests/check.sh; do
	bash -n "$script" || bad "syntax: $script"
done

repo=${REPO:-https://repo-default.voidlinux.org/current}
# woofix-* come from woofix-packages, which has its own checks.
for pkg in $(words packages.txt); do
	[[ $pkg == woofix-* ]] && continue
	xbps-query -R --repository="$repo" "$pkg" >/dev/null || bad "no such package: $pkg"
done

exit $fail
