#!/bin/bash
PF_WORK=${PF_WORK:-/mnt/d/frame-work}   # a roomy NTFS folder for the Docker loop image and logs
PF_REPO=${PF_REPO:-$PF_WORK/frame-os}     # where this repo's frame-os/ lives
# One WSL process: put Docker on the D: loop, then build. The loop mount
# dies if this distro exits, so this script has to stay in the foreground.
set -euo pipefail
echo "GO_START $(date -u +%Y-%m-%dT%H:%M:%SZ)"
sudo systemctl stop docker.socket docker.service || true
sudo killall dockerd || true
sudo killall containerd || true
sleep 1
if findmnt -n /mnt/docker-data >/dev/null 2>&1; then
  src=$(findmnt -n -o SOURCE /mnt/docker-data || true)
  case "$src" in
    /dev/loop*) ;;
    *) sudo umount /mnt/docker-data || true ;;
  esac
fi
sudo mkdir -p /mnt/docker-data
src=$(findmnt -n -o SOURCE /mnt/docker-data 2>/dev/null || true)
case "$src" in
  /dev/loop*) ;;
  *) sudo mount -o loop ${PF_WORK:-/mnt/d/frame-work}/docker.img /mnt/docker-data ;;
esac
src=$(findmnt -n -o SOURCE /mnt/docker-data)
echo "DATA_SRC $src"
case "$src" in
  /dev/loop*) ;;
  *) echo "STOP: docker data is not the D: loop ($src)"; exit 1 ;;
esac
df -h /mnt/docker-data
sudo systemctl start docker.service
ok=0
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30; do
  if sudo docker info >/dev/null 2>&1; then
    ok=1
    break
  fi
  sleep 1
done
[ "$ok" = 1 ]
root=$(sudo docker info | awk -F: '/Docker Root Dir/{gsub(/ /,"",$2); print $2}')
echo "DOCKER_ROOT $root"
[ "$root" = "/mnt/docker-data" ]
exec bash "$(dirname "$0")/run-build.sh"
