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
if grep -E '^[A-Za-z]+=' rootfs/usr/share/color-schemes/WoofixNight.colors \
	| grep -E '^(Background|Foreground|Decoration|active|inactive)' \
	| grep -vqE '=[0-9]{1,3},[0-9]{1,3},[0-9]{1,3}$'; then
	bad "WoofixNight.colors has a colour that is not r,g,b"
fi

exit $fail
