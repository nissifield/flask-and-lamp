#!/bin/sh
# Maintainers only. Populate an empty staging directory from authenticated Ubuntu archives.
set -eu
dest=$(realpath "${1:?Pass an empty staging directory}")
test -d "$dest"
test -z "$(ls -A "$dest")"
podman run --pull=never --rm --security-opt label=disable \
  -v "$dest:/output:rw" -v /etc/ssl/certs/ca-certificates.crt:/etc/ssl/certs/ca-certificates.crt:ro \
  docker.io/library/ubuntu:24.04 sh -ec '
    test "$(dpkg --print-architecture)" = amd64
    sed -i "s,http://,https://,g" /etc/apt/sources.list.d/ubuntu.sources
    apt-get -o Acquire::Retries=3 update --error-on=any
    apt-get -o Acquire::Retries=3 --download-only --no-install-recommends -y install \
      python3 python3-gi gir1.2-gtk-3.0 python3-tk python3-yaml python3-dotenv \
      podman uidmap aardvark-dns slirp4netns gnupg curl openssl ca-certificates \
      dbus-user-session libnss3-tools pinentry-gnome3
    cd /var/cache/apt/archives
    cp -- *.deb /output/
    for f in *.deb; do
      pkg=$(dpkg-deb -f "$f" Package)
      ver=$(dpkg-deb -f "$f" Version)
      src=$(dpkg-deb -f "$f" Source)
      printf "%s\t%s\t%s\t%s\n" "$pkg" "$ver" "${src:-$pkg}" "$f"
    done > /output/packages.tsv
  '
