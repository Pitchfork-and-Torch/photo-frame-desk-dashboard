#!/bin/sh
# Copy one desk file to the frame, or ping it. The file name is an allowlist.
# usage: push.sh <frame-ip> <usage.txt|cash.txt|reminders.txt|ping>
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
  usage.txt|cash.txt|reminders.txt) ;;
  *) exit 2 ;;
esac
# shellcheck disable=SC2086
scp $ssh_opts "$DESK_STATE_DIR_WSL/$name" "$FRAME_USER@${ip}:/tmp/pf-desk-$name"
# shellcheck disable=SC2086
ssh $ssh_opts "$FRAME_USER@${ip}" "mv /tmp/pf-desk-$name $REMOTE_DIR/$name && chmod 644 $REMOTE_DIR/$name"
