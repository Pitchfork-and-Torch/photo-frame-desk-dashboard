#!/bin/bash
PF_WORK=${PF_WORK:-/mnt/d/frame-work}   # a roomy NTFS folder for the Docker loop image and logs
PF_REPO=${PF_REPO:-$PF_WORK/frame-os}     # where this repo's frame-os/ lives
set -euo pipefail
IMG=${PF_WORK:-/mnt/d/frame-work}/docker.img
MNT=/mnt/docker-data
LOG=${PF_WORK:-/mnt/d/frame-work}/setup.log
exec > >(tee -a "$LOG") 2>&1
echo "SETUP_START $(date -u +%H:%M:%S)"
sudo mkdir -p "$MNT" ${PF_WORK:-/mnt/d/frame-work} /etc/docker
if [ ! -f "$IMG" ]; then
  sudo truncate -s 60G "$IMG"
  sudo mkfs.ext4 -F -L dockerdata "$IMG"
fi
if ! mountpoint -q "$MNT"; then
  sudo mount -o loop "$IMG" "$MNT"
fi
printf '%s\n' '{"data-root":"/mnt/docker-data","storage-driver":"overlay2"}' | sudo tee /etc/docker/daemon.json >/dev/null
export DEBIAN_FRONTEND=noninteractive
sudo apt-get update
sudo apt-get install -y docker.io qemu-user-binfmt libdigest-sha-perl
sudo service docker stop || true
sudo killall dockerd || true
sleep 1
if command -v systemctl >/dev/null 2>&1 && systemctl is-system-running >/dev/null 2>&1; then
  sudo systemctl start docker
else
  sudo nohup dockerd >${PF_WORK:-/mnt/d/frame-work}/dockerd.log 2>&1 &
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
    sudo docker info >/dev/null 2>&1 && break
    sleep 1
  done
fi
sudo docker info >/dev/null
ARCH=$(sudo docker run --rm --platform linux/arm/v7 arm32v7/alpine:3.20 uname -m)
echo "ARM_UNAME=$ARCH"
if [ "$ARCH" != armv7l ]; then
  echo "SETUP_FAILED arm emulation returned $ARCH"
  exit 1
fi
echo "SETUP_OK"
