# Changes from upstream

`frame-os/` is a snapshot of [pangoleen/ormarch-picture-frame](https://github.com/pangoleen/ormarch-picture-frame)
(upstream commit `4207b5c`, MIT, Paolo Rosson) with one extra commit on top. The same change is in
`patches/0001-pf1007l-bringup-fixes-for-linux-wsl-builds.patch`.

| File | Change | Why |
|---|---|---|
| `image/build.sh` | `df -g` → `df -B1`, `stat -f %z` → `stat -c %s` | Build with GNU coreutils (Linux / WSL), not only macOS BSD tools. |
| `port/frame/pf-install-yt-dlp` | Compare versions numerically | yt-dlp prints `2026.08.19` for release `2026.8.19`, so the string compare reinstalled every time. |
| `port/frame/qol/pf-webview` | `MOZ_WEBRENDER=0` for the kiosk | Software WebRender is steadier on the Mali-400 for the dashboard page. |
| `port/frame/tune-hypr.py` | Handle Omarchy's newer `scale = "auto"`, rotate the panel (`transform = 3`) and map touch (`transform = 6`) | The pinned Omarchy tree changed its default; this frame is used in landscape. |
