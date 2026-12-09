#!/bin/bash
# Sign a Woofix ISO with the release key. Run on the offline signing machine,
# never in CI: the secret key must not leave that machine.
#
# Usage: tools/sign-iso.sh SECRET_KEY ISO
# Writes ISO.minisig next to the ISO and checks it against woofix.pub.

set -euo pipefail

key=$1 iso=$2
repo=$(cd "$(dirname "$0")/.." && pwd)

minisign -S -s "$key" -m "$iso" -x "$iso.minisig" \
	-t "$(basename "$iso") sha256 $(sha256sum "$iso" | cut -d' ' -f1)"
minisign -V -p "$repo/woofix.pub" -m "$iso" -x "$iso.minisig"
