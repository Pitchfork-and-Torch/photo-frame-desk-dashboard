#!/bin/sh
# Copy the dashboard (HTML/CSS + current text files) to the frame, restart the kiosk
# web view, and pull back a screenshot to ./state/frame-screenshot.png.
# usage: deploy.sh <frame-ip>
set -eu
. "$(cd "$(dirname "$0")" && pwd)/_common.sh"
ip=${1:-${FRAME_HOST:?set FRAME_HOST or pass the frame IP}}
files="$DASH_DIR/desk.css $DASH_DIR/index.html"
for f in usage.txt cash.txt reminders.txt; do
  [ -f "$DESK_STATE_DIR_WSL/$f" ] && files="$files $DESK_STATE_DIR_WSL/$f"
done
# shellcheck disable=SC2086
scp $ssh_opts $files "$FRAME_USER@${ip}:$REMOTE_DIR/"
# shellcheck disable=SC2086
ssh $ssh_opts "$FRAME_USER@${ip}" "sh -s" <<'REMOTE'
export XDG_RUNTIME_DIR=/run/user/$(id -u)
export WAYLAND_DISPLAY=wayland-1
sig=$(ls "$XDG_RUNTIME_DIR/hypr" | head -n 1)
export HYPRLAND_INSTANCE_SIGNATURE=$sig
chmod 644 ~/.local/share/pf-dashboard/*
~/.local/bin/pf-webview stop || true
pkill -x firefox || true
rm -rf ~/.local/share/pf-webview/profile/cache2
nohup ~/.local/bin/pf-webview start >/tmp/pf-wv.log 2>&1 &
sleep 22
grim /tmp/pf-desk.png
echo RESTARTED
REMOTE
mkdir -p "$here/state"
# shellcheck disable=SC2086
scp $ssh_opts "$FRAME_USER@${ip}:/tmp/pf-desk.png" "$here/state/frame-screenshot.png"
echo DEPLOY_DONE
