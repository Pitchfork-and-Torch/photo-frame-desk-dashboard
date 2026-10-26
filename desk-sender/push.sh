#!/bin/sh
# Copy one desk file to the frame, or ping it. The file name is an allowlist.
# usage: push.sh <frame-ip> <usage.txt|cash.txt|reminders.txt|data/<name>.json|ping>
# data/*.json files are read from $DESK_DATA_JSON_DIR (for the current dashboard/).
set -eu
. "$(cd "$(dirname "$0")" && pwd)/_common.sh"
ip=$1
name=$2
case $ip in
  "$FRAME_SUBNET".*) ;;
  *) exit 2 ;;
esac
if [ "$name" = "ping" ]; then
  # shellcheck disable=SC2086
  exec ssh $ssh_opts "$FRAME_USER@${ip}" true
fi
case $name in
  usage.txt|cash.txt|reminders.txt) src=$DESK_STATE_DIR_WSL/$name ;;
  data/usage.json|data/cash.json|data/dues.json|data/projects.json|data/health.json|data/weather.json|data/events.json|data/render-status.json|data/now-playing.json)
    src=${DESK_DATA_JSON_DIR:?set DESK_DATA_JSON_DIR}/${name#data/} ;;
  *) exit 2 ;;
esac
tmp=/tmp/pf-desk-$(basename "$name")
# shellcheck disable=SC2086
scp $ssh_opts "$src" "$FRAME_USER@${ip}:$tmp"
# shellcheck disable=SC2086
ssh $ssh_opts "$FRAME_USER@${ip}" "mv $tmp $REMOTE_DIR/$name && chmod 644 $REMOTE_DIR/$name"
