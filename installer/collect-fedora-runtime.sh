#!/bin/sh
# On a trusted Fedora 45 x86_64 build machine. Do not use third-party repositories.
set -eu
dest=${1:?Choose a destination for the offline Fedora runtime}
mkdir -p "$dest"
test -z "$(ls -A "$dest")" || { echo "Choose an empty package folder." >&2; exit 1; }
exec dnf5 --repo=fedora --repo=updates --setopt=install_weak_deps=False \
  download --arch=x86_64 --arch=noarch --resolve --alldeps --together --destdir="$dest" \
  python3 python-unversioned-command python3-gobject gobject-introspection gtk3 python3-tkinter python3-pyyaml python3-dotenv firefox \
  nss-tools podman shadow-utils passt netavark aardvark-dns gnupg2 gnupg2-gpg-agent \
  gnupg2-gpgconf gnupg2-verify pinentry-gnome3 curl openssl ca-certificates tar procps-ng util-linux-core
