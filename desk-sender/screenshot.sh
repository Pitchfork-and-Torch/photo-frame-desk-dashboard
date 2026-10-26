#!/bin/sh
# Grab what the frame is showing right now into ./state/frame-screenshot.png.
set -eu
. "$(cd "$(dirname "$0")" && pwd)/_common.sh"
ip=${1:-${FRAME_HOST:?set FRAME_HOST or pass the frame IP}}
# shellcheck disable=SC2086
ssh $ssh_opts "$FRAME_USER@${ip}" "sh -s" <<'REMOTE'
export XDG_RUNTIME_DIR=/run/user/$(id -u)
export WAYLAND_DISPLAY=wayland-1
export HYPRLAND_INSTANCE_SIGNATURE=$(ls "$XDG_RUNTIME_DIR/hypr" | head -n 1)
grim /tmp/pf-desk-now.png
REMOTE
mkdir -p "$here/state"
# shellcheck disable=SC2086
scp $ssh_opts "$FRAME_USER@${ip}:/tmp/pf-desk-now.png" "$here/state/frame-screenshot.png"
echo COPIED
