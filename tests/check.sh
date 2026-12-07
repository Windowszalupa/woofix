#!/bin/bash
# Fast checks before the long ISO build. Needs xbps, nft and python3
# (all in the void-mklive container), run as root for nft.

set -euo pipefail
cd "$(dirname "$0")/.."

fail=0
bad() { echo "FAIL: $*" >&2; fail=1; }
words() { sed 's/#.*//' "$1" | xargs; }

for script in build.sh postsetup.sh tests/check.sh; do
	bash -n "$script" || bad "syntax: $script"
done

while IFS= read -r json; do
	python3 -m json.tool "$json" >/dev/null || bad "invalid JSON: $json"
done < <(find rootfs -name '*.json')

nft -c -f rootfs/etc/nftables.conf || bad "nftables.conf does not load"

repo=${REPO:-https://repo-default.voidlinux.org/current}
for pkg in $(words packages.txt); do
	xbps-query -R --repository="$repo" "$pkg" >/dev/null || bad "no such package: $pkg"
done

# Every colour in the KDE scheme is an "r,g,b" triple.
not_rgb=$(grep -E '^(Background|Foreground|Decoration|active|inactive)[A-Za-z]*=' \
	rootfs/usr/share/color-schemes/WoofixNight.colors \
	| grep -vE '=[0-9]{1,3},[0-9]{1,3},[0-9]{1,3}$' || true)
[ -z "$not_rgb" ] || bad "WoofixNight.colors, not r,g,b: $not_rgb"

exit $fail
