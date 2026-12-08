#!/bin/bash
# Build the Woofix packages with xbps-src into a local repository.
# Run as a normal user (xbps-src refuses root) on Void Linux, or in the
# ghcr.io/void-linux/void-glibc-full container as a member of xbuilder.
#
# Usage: ./build.sh [output-dir] [package...]
#   output-dir  where the .xbps files and the repodata go (default: ./out)
#   package     what to build (default: everything in srcpkgs)

set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=sources.sh
. "$here/sources.sh"

out=${1:-$here/out}
shift || :
mkdir -p "$out"
out=$(cd "$out" && pwd)

if [ $# -gt 0 ]; then
	pkgs=("$@")
else
	pkgs=()
	for dir in "$here"/srcpkgs/*/; do
		pkgs+=("$(basename "$dir")")
	done
fi

vp=${VOID_PACKAGES:-$here/.void-packages}
if [ ! -d "$vp/.git" ]; then
	git clone -q --filter=tree:0 https://github.com/void-linux/void-packages "$vp"
fi
git -C "$vp" fetch -q --filter=tree:0 origin "$VOID_PACKAGES_REV"
git -C "$vp" checkout -q --force "$VOID_PACKAGES_REV"
git -C "$vp" clean -qfd srcpkgs

cp -r "$here"/srcpkgs/* "$vp/srcpkgs/"
cat > "$vp/etc/conf" <<CONF
XBPS_CHROOT_CMD=${XBPS_CHROOT_CMD:-uchroot}
XBPS_HOSTDIR=$vp/hostdir
CONF

cd "$vp"
[ -f masterdir-x86_64/.xbps_chroot_init ] || ./xbps-src binary-bootstrap
for pkg in $(./xbps-src sort-dependencies "${pkgs[@]}"); do
	./xbps-src -j"$(nproc)" pkg "$pkg"
done

for pkg in "${pkgs[@]}"; do
	cp hostdir/binpkgs/"$pkg"-[0-9]*.xbps "$out/"
done
xbps-rindex -a "$out"/*.xbps
ls -l "$out"
