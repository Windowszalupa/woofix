#!/bin/bash
# Build the Woofix OS live ISO (KDE Plasma) with void-mklive.
# Run as root on Void Linux or in the ghcr.io/void-linux/void-mklive
# container, the way Void builds its own ISOs.
#
# Usage: WOOFIX_REPO=<dir> ./build.sh [output-dir]    (default: ./out)
# WOOFIX_REPO is a local repository built by woofix-packages/build.sh at
# WOOFIX_PACKAGES_REV from sources.sh. REPO overrides the Void mirror.

set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=sources.sh
. "$here/sources.sh"

out=${1:-$here/out}
mkdir -p "$out"
out=$(cd "$out" && pwd)
repo=${REPO:-https://repo-default.voidlinux.org/current}
woofix_repo=$(cd "${WOOFIX_REPO:?set WOOFIX_REPO to the built woofix-packages}" && pwd)
iso="woofix-live-x86_64-$(date -u +%Y%m%d)-kde.iso"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Words from a list file, without comments.
words() { sed 's/#.*//' "$1" | xargs; }

git clone -q https://github.com/void-linux/void-mklive "$work/mklive"
git -C "$work/mklive" checkout -q "$MKLIVE_REV"
# Woofix changes to void-installer and the live initramfs; see the patch header.
git -C "$work/mklive" apply "$here/patches/mklive-woofix.patch"

include="$work/include"
cp -a "$here/rootfs" "$include"

# The Void text installer, as mkiso.sh adds it.
mkdir -p "$include/usr/bin"
sed "s/@@MKLIVE_VERSION@@/${MKLIVE_REV:0:8}/" "$work/mklive/installer.sh" \
	> "$include/usr/bin/void-installer"
chmod 755 "$include/usr/bin/void-installer"

cd "$work/mklive"
SPLASH_IMAGE="$here/artwork/splash.png" ./mklive.sh \
	-a x86_64 -r "$woofix_repo" -r "$repo" -o "$out/$iso" \
	-l ru_RU.UTF-8 -T "Woofix OS" -C "quiet splash" \
	-p "$(words "$here/packages.txt")" \
	-S "$(words "$here/services.txt")" \
	-I "$include" -x "$here/postsetup.sh"

cd "$out"
sha256sum "$iso" > "$iso.sha256"
echo "$out/$iso"
