#!/bin/sh
# Shared SSH settings for the desk scripts. Values come from ../.env (copy .env.example).
here=$(cd "$(dirname "$0")" && pwd)
[ -f "$here/../.env" ] && . "$here/../.env"
FRAME_USER=${FRAME_USER:-frame}
FRAME_SSH_KEY=${FRAME_SSH_KEY:-$HOME/.ssh/frame_ed25519}
FRAME_KNOWN_HOSTS=${FRAME_KNOWN_HOSTS:-$HOME/.ssh/frame_known_hosts}
# The image's host key was first trusted over the USB link (10.55.0.1), so pin it under that alias.
FRAME_HOST_KEY_ALIAS=${FRAME_HOST_KEY_ALIAS:-10.55.0.1}
FRAME_SUBNET=${FRAME_SUBNET:-192.168.1}
DESK_STATE_DIR_WSL=${DESK_STATE_DIR_WSL:-$here/state}
DASH_DIR=${DASH_DIR:-$here/../dashboard-v1}
REMOTE_DIR=/home/$FRAME_USER/.local/share/pf-dashboard
kh=/tmp/pf-known-hosts
cp "$FRAME_KNOWN_HOSTS" "$kh"
chmod 644 "$kh"
ssh_opts="-i $FRAME_SSH_KEY -o IdentitiesOnly=yes -o UserKnownHostsFile=$kh -o StrictHostKeyChecking=yes -o HostKeyAlias=$FRAME_HOST_KEY_ALIAS -o ConnectTimeout=8 -o BatchMode=yes"
