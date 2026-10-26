#!/bin/bash
# Build the PF1007L SD image inside WSL. Stdout goes to the terminal and to build.log.
# Needs: PF1007L_TOUCH_FIRMWARE=/path/to/gsl_m86_hd.fw (extracted from YOUR frame's
# stock firmware - see frame-os/image/vendor/README.md; it is not redistributable).
set -u
PF_WORK=${PF_WORK:-/mnt/d/frame-work}
PF_REPO=${PF_REPO:-$PF_WORK/frame-os}
: "${PF1007L_TOUCH_FIRMWARE:?set PF1007L_TOUCH_FIRMWARE to your extracted gsl_m86_hd.fw}"
cd "$PF_REPO"
LOG=$PF_WORK/build.log
: > "$LOG"
exec > >(tee -a "$LOG") 2>&1
echo "BUILD_START $(date -u +%Y-%m-%dT%H:%M:%SZ)"
cp -f "$PF1007L_TOUCH_FIRMWARE" image/vendor/gsl_m86_hd.fw
mkdir -p refs/aic/pkgcache image/cache
H=linux-armv7-headers-7.2.10-1-armv7h.pkg.tar.xz
K=linux-armv7-7.2.10-1-armv7h.pkg.tar.xz
cp -f "refs/kernel/pkgcache/$H" "refs/aic/pkgcache/$H"
cp -f "refs/kernel/pkgcache/$K" "image/cache/$K"
cp -f "refs/kernel/pkgcache/$K.sig" "image/cache/$K.sig"
set +e
sudo -E bash image/build.sh
ec=$?
echo "BUILD_EXIT $ec"
exit "$ec"
