# Third-party notices

| Component | Where | License | Notes |
|---|---|---|---|
| ormarch-picture-frame (Paolo Rosson) | `frame-os/` | MIT, see `frame-os/LICENSE` | Snapshot of the upstream repo plus four small build/kiosk fixes, listed in `frame-os/CHANGES-FROM-UPSTREAM.md`. Upstream: https://github.com/pangoleen/ormarch-picture-frame |
| claude-code-smartpi (Yumi-Lab) | `frame-os/port/third_party/claude-code-smartpi/` | see its `LICENSE` and `THIRD_PARTY.md` | Vendored by upstream, unchanged. |
| Omarchy, Hyprland, Arch Linux ARM, Linux, U-Boot, AIC8800 driver | fetched at build time | their own licenses | Not stored in this repo. |

## Not included: obtain from the vendor / original source

- **Silead touch firmware** (`gsl_m86_hd.fw`, extracted from `gslX680new.ko` on the frame's stock Android firmware). Proprietary. Extract it from **your own** frame with `frame-os/image/vendor/extract_gsl_fw.py`.
- **AIC8800 Wi-Fi/Bluetooth firmware blobs.** Fetched from the pinned radxa-pkg/aic8800 source at build time (`windows-build/extract-fw.sh`); not redistributed here.
- **Prebuilt SD-card image, kernel modules, U-Boot binaries.** Build them yourself; prebuilt images would contain vendor firmware.
- **Dashboard fonts** (Clash Display 600, Satoshi 500). Free from Fontshare (https://www.fontshare.com), but not redistributed here. Drop the `.woff2` files into `dashboard/fonts/` and `dashboard-v1/fonts/`, or the dashboard falls back to `sans-serif`.
