#!/bin/sh
# Copy the current dashboard (dashboard/) to the frame and install its local web server unit.
# Data: uses DESK_DATA_JSON_DIR (your real data/*.json, kept out of git) if set, else the MOCK files.
# The kiosk (pf-webview) opens http://127.0.0.1:8085/ when pf-dashboard.service is enabled.
# usage: deploy-dashboard.sh [frame-ip]
set -eu
. "$(cd "$(dirname "$0")" && pwd)/_common.sh"
ip=${1:-${FRAME_HOST:?set FRAME_HOST or pass the frame IP}}
dash=$here/../dashboard
data=${DESK_DATA_JSON_DIR:-$dash/data}
cfg=$dash/config.toml
[ -f "$cfg" ] || cfg=$dash/config.example.toml
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/data"
cp "$dash/index.html" "$dash/desk.css" "$dash/app.js" "$stage/"
cp "$cfg" "$stage/config.toml"
cp "$data"/*.json "$stage/data/"
[ -d "$dash/fonts" ] && cp -r "$dash/fonts" "$stage/fonts"
# shellcheck disable=SC2086
ssh $ssh_opts "$FRAME_USER@${ip}" "mkdir -p $REMOTE_DIR/data ~/.config/systemd/user"
# shellcheck disable=SC2086
scp -r $ssh_opts "$stage"/* "$FRAME_USER@${ip}:$REMOTE_DIR/"
# shellcheck disable=SC2086
scp $ssh_opts "$dash/systemd/pf-dashboard.service" "$FRAME_USER@${ip}:.config/systemd/user/"
# shellcheck disable=SC2086
ssh $ssh_opts "$FRAME_USER@${ip}" "systemctl --user daemon-reload && systemctl --user enable --now pf-dashboard.service"
echo DEPLOY_DONE
