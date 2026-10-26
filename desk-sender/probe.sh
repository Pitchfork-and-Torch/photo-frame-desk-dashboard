#!/bin/sh
# Read-only: check the frame's dashboard folder and how the kiosk picks its URL.
set -eu
. "$(cd "$(dirname "$0")" && pwd)/_common.sh"
ip=${1:-${FRAME_HOST:?set FRAME_HOST or pass the frame IP}}
# shellcheck disable=SC2086
ssh $ssh_opts "$FRAME_USER@${ip}" "echo PING_OK; ls -la ~/.local/share/pf-dashboard | head -n 40; echo '---WEBVIEW---'; grep -n 'http\|firefox\|URL\|url' ~/.local/bin/pf-webview | head -n 40"
