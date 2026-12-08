#!/bin/bash
# Build the Woofix OS live ISO (KDE Plasma) with void-mklive.
# Run as root on Void Linux or in the ghcr.io/void-linux/void-mklive
# container, the way Void builds its own ISOs.
#
# Usage: ./build.sh [output-dir]    (default: ./out)
# REPO overrides the Void mirror.

set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=sources.sh
. "$here/sources.sh"

out=${1:-$here/out}
mkdir -p "$out"
out=$(cd "$out" && pwd)
repo=${REPO:-https://repo-default.voidlinux.org/current}
iso="woofix-live-x86_64-$(date -u +%Y%m%d)-kde.iso"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Words from a list file, without comments.
words() { sed 's/#.*//' "$1" | xargs; }

# Download a file and check it against its git blob hash.
fetch() {
	local url=$1 dest=$2 blob=$3
	curl -fsSL "$url" -o "$dest"
	if [ "$(git hash-object "$dest")" != "$blob" ]; then
		echo "build.sh: $url does not match the pinned hash" >&2
		exit 1
	fi
}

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

for entry in "${FONTS[@]}"; do
	read -r path blob <<<"$entry"
	name=$(basename "$path")
	case $name in
		OFL.txt) dest="$include/usr/share/licenses/$(basename "$(dirname "$path")")/OFL.txt" ;;
		*) dest="$include/usr/share/fonts/woofix/$name" ;;
	esac
	mkdir -p "$(dirname "$dest")"
	url_path=${path//\[/%5B}
	fetch "https://raw.githubusercontent.com/google/fonts/$FONTS_REV/${url_path//\]/%5D}" "$dest" "$blob"
done

mkdir -p "$include/etc/flatpak/remotes.d"
curl -fsSL https://dl.flathub.org/repo/flathub.flatpakrepo \
	-o "$include/etc/flatpak/remotes.d/flathub.flatpakrepo"

cd "$work/mklive"
SPLASH_IMAGE="$here/artwork/splash.png" ./mklive.sh \
	-a x86_64 -r "$repo" -o "$out/$iso" \
	-l ru_RU.UTF-8 -T "Woofix OS" -C "quiet splash" \
	-p "$(words "$here/packages.txt")" \
	-S "$(words "$here/services.txt")" \
	-I "$include" -x "$here/postsetup.sh"

cd "$out"
sha256sum "$iso" > "$iso.sha256"
echo "$out/$iso"
