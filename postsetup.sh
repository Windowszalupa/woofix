#!/bin/bash
# mklive.sh postsetup hook: runs on the build host before the initramfs
# is generated. $1 is the root of the live system.

set -euo pipefail
root=$1

# PipeWire as the sound server, the same links mkiso.sh makes.
mkdir -p "$root/etc/xdg/autostart" "$root/etc/pipewire/pipewire.conf.d" "$root/etc/alsa/conf.d"
ln -sf /usr/share/applications/pipewire.desktop "$root/etc/xdg/autostart/"
ln -sf /usr/share/examples/wireplumber/10-wireplumber.conf "$root/etc/pipewire/pipewire.conf.d/"
ln -sf /usr/share/examples/pipewire/20-pipewire-pulse.conf "$root/etc/pipewire/pipewire.conf.d/"
ln -sf /usr/share/alsa/alsa.conf.d/50-pipewire.conf "$root/etc/alsa/conf.d/"
ln -sf /usr/share/alsa/alsa.conf.d/99-pipewire-default.conf "$root/etc/alsa/conf.d/"

# Fonts added from build.sh.
chroot "$root" fc-cache -f
