#!/bin/bash
# Fast checks before the package build. Needs xtools (xlint), nft and
# python3; run as root for nft.

set -euo pipefail
cd "$(dirname "$0")/.."

fail=0
bad() { echo "FAIL: $*" >&2; fail=1; }

for script in build.sh tests/check.sh; do
	bash -n "$script" || bad "syntax: $script"
done

# The maintainer is the GitHub noreply address on purpose: no personal
# mail in a public repository. xlint wants a deliverable one, so that one
# message is dropped and every other xlint finding still fails the check.
for template in srcpkgs/*/template; do
	lint=$(xlint "$template" | grep -v 'maintainer needs a valid address' || true)
	[ -z "$lint" ] || bad "xlint: $lint"
done

for license in srcpkgs/*/files/LICENSE-MIT; do
	cmp -s LICENSE-MIT "$license" || bad "$license differs from LICENSE-MIT"
done

while IFS= read -r json; do
	python3 -m json.tool "$json" >/dev/null || bad "invalid JSON: $json"
done < <(find srcpkgs -name '*.json')

nft -c -f srcpkgs/woofix-base/files/nftables.conf || bad "nftables.conf does not load"

# Every colour in the KDE scheme is an "r,g,b" triple.
not_rgb=$(grep -E '^(Background|Foreground|Decoration|active|inactive)[A-Za-z]*=' \
	srcpkgs/woofix-kde/files/WoofixNight.colors \
	| grep -vE '=[0-9]{1,3},[0-9]{1,3},[0-9]{1,3}$' || true)
[ -z "$not_rgb" ] || bad "WoofixNight.colors, not r,g,b: $not_rgb"

exit $fail
