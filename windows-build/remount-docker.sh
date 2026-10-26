#!/bin/bash
PF_WORK=${PF_WORK:-/mnt/d/frame-work}   # a roomy NTFS folder for the Docker loop image and logs
PF_REPO=${PF_REPO:-$PF_WORK/frame-os}     # where this repo's frame-os/ lives
set -euo pipefail
echo STOP
sudo systemctl stop docker.socket docker.service || true
sudo killall dockerd || true
sudo killall containerd || true
sleep 1
if findmnt -n /mnt/docker-data >/dev/null 2>&1; then
  src=$(findmnt -n -o SOURCE /mnt/docker-data)
  echo "current source $src"
  case "$src" in
    /dev/loop*) echo already-loop ;;
    *) sudo umount /mnt/docker-data ;;
  esac
fi
sudo mkdir -p /mnt/docker-data
src=$(findmnt -n -o SOURCE /mnt/docker-data 2>/dev/null || true)
case "$src" in
  /dev/loop*) ;;
  *) sudo mount -o loop ${PF_WORK:-/mnt/d/frame-work}/docker.img /mnt/docker-data ;;
esac
echo MOUNTED
findmnt /mnt/docker-data
df -h /mnt/docker-data
echo START
if command -v systemctl >/dev/null 2>&1; then
  sudo systemctl start docker.service
else
  sudo nohup dockerd >${PF_WORK:-/mnt/d/frame-work}/dockerd.log 2>&1 &
fi
ok=0
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 30; do
  if sudo docker info >/dev/null 2>&1; then
    ok=1
    break
  fi
  sleep 1
done
if [ "$ok" != 1 ]; then
  echo DOCKER_FAILED
  sudo journalctl -u docker --no-pager -n 30 || true
  tail -30 ${PF_WORK:-/mnt/d/frame-work}/dockerd.log || true
  exit 1
fi
sudo docker info | grep "Docker Root Dir"
sudo docker info | grep "Server Version"
df -h /mnt/docker-data
echo DOCKER_READY
