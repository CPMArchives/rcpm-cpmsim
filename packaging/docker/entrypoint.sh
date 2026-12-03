#!/bin/sh
set -eu
if [ ! -e /data/.rcpm-installed ]; then
    if [ -n "$(ls -A /data)" ]; then
        echo 'Refusing to initialize nonempty /data without .rcpm-installed' >&2
        exit 1
    fi
    cp -a /opt/rcpm-seed/. /data/
    touch /data/.rcpm-installed
fi
# Initialized volumes may still contain an older, inherently exact-port launcher.
# Do not pass a new flag to that retained runtime or silently migrate its files.
case "$(/data/runtime/rcpm --help)" in
    *--strict-port*) exec /data/runtime/rcpm --address 0.0.0.0 --strict-port YES "$@" ;;
    *) exec /data/runtime/rcpm --address 0.0.0.0 "$@" ;;
esac
