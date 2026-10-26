#!/bin/bash
PF_WORK=${PF_WORK:-/mnt/d/frame-work}   # a roomy NTFS folder for the Docker loop image and logs
PF_REPO=${PF_REPO:-$PF_WORK/frame-os}     # where this repo's frame-os/ lives
set -euo pipefail
CLONE=${PF_REPO:-$PF_WORK/frame-os}/refs/aic/radxa-pkg_aic8800
COMMIT=e9e43ed79c50483080e9bcdfb08caeeb869d7191
cd "$CLONE"
git cat-file -e "${COMMIT}^{commit}"
git archive "$COMMIT" src/SDIO/driver_fw/fw/aic8800DC | tar -x
n=$(find src/SDIO/driver_fw/fw/aic8800DC -type f | wc -l)
echo "FW_FILES $n"
find src/SDIO/driver_fw/fw/aic8800DC -type f -printf '%s %p\n' | sort
