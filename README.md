# Photo Frame Desk Dashboard

Project page: https://github.com/Pitchfork-and-Torch/photo-frame-desk-dashboard

A ~$50 Amazon digital photo frame, flashed with **Omarchy Linux** (Arch Linux ARM + Hyprland),
turned into an always-on desk dashboard. The frame just shows a full-screen web page; the desk PC
does the thinking and pushes a few small text files to it over SSH on the local network.

![Desk dashboard on the frame, rendered at 1280x800 with mock data](docs/img/dashboard-mock.png)

*The current dashboard (`dashboard/`), rendered headless at 1280x800 with the MOCK data in `dashboard/data/`.*

What the current screen (`dashboard/`, the version running on the frame) shows:

- **Top bar**: clock, date, weather with sunrise/sunset and moon phase, three freshness dots (usage, cash, PC health) and a LOCAL chip. The clock and the night window use `America/New_York` unless `config.toml` sets `tz`.
- **Next up**: the next bill that is still due, as a big countdown ("in 2 days"), its amount and date, and the one after it. If every bill is already past, it shows the most recent one.
- **Grok Bot usage**: a ring with the percent used, when it resets, and pace (ahead of or behind the cycle)
- **Cash**: balance, floor, next payday and a runway bar
- **Next 14 days**: a strip with a dot for each bill and payday
- **Releases**: countdowns to upcoming events; a release can take over the screen with a big clock
- **Render / PC health** (add-ons): shows a render job's progress when the desk PC reports one
- **Ticker**: reminders and project lines, one at a time
- **Night mode** (23:00-07:00 by default): big clock, next item and weather over a dimmed slideshow;
  burn-in shift; press `P` (or `?mode=privacy`) to mask every money figure. `?mode=day` / `?mode=night` force a mode.

Older versions are kept for reference: `dashboard-v1/` is the first single-page layout
(DESK / ON THIS FRAME header, usage bar, numbered Cash / Due / Projects / Desk boxes, reading three text files).

> Every bill, balance and reminder in this repo is **mock data**.

## Preview on this PC

The page loads JSON with `fetch`, so open it through a small local server, not as a file.

```
python -m http.server 8085 --directory dashboard
```

Then open <http://127.0.0.1:8085/?mode=day>. The figures are the mock files in `dashboard/data/`. Add `?mode=night` or `?mode=privacy` to force those modes. Press `P` to mask money figures. The same command with `--directory dashboard-v1` previews the older layout.

## Hardware

| | |
|---|---|
| Frame | **Humblestead Digital Picture Frame, 10.1 inch**, 32 GB storage, 1280x800 IPS touchscreen, Wi-Fi, ships with the AiMOR photo-frame app. About $50 on [Amazon](https://a.co/d/0hUOcQXX). |
| Board (per upstream) | PF1007L board: Allwinner A33 (4x Cortex-A7, armv7), 1 GB RAM, Mali-400 GPU, 800x1280 DSI panel used in landscape, Silead touch, AIC8800DC Wi-Fi/Bluetooth |
| Boots from | a microSD card (the stock eMMC is left alone) |
| Desk PC | any Windows PC with WSL2 (Ubuntu) and Docker for the image build; Linux works too |

Different production runs of these frames can use different boards. Check yours against
[`frame-os/docs/hardware.md`](frame-os/docs/hardware.md) before flashing.

## Repo layout

| Path | What it is |
|---|---|
| `frame-os/` | The Omarchy-on-PF1007L OS build: SD image builder, kernel/DTS patches, Wi-Fi, Hyprland/Omarchy overlay, kiosk web view (`pf-webview`). A snapshot of [ormarch-picture-frame](https://github.com/pangoleen/ormarch-picture-frame) by Paolo Rosson (MIT) plus small fixes in [`CHANGES-FROM-UPSTREAM.md`](frame-os/CHANGES-FROM-UPSTREAM.md). |
| `dashboard/` | **The current dashboard**, as running on the frame: `index.html`, `desk.css`, `app.js`, `config.example.toml`, MOCK `data/*.json`, and `systemd/pf-dashboard.service` (a local-only web server on 127.0.0.1:8085 that the kiosk opens). |
| `dashboard-v1/` | The first layout: one HTML file + CSS reading `usage.txt`, `cash.txt`, `reminders.txt`. Ships with mock files. |
| `desk-sender/` | Runs on the desk PC: builds the three text files and pushes them to the frame (`publish_frame.py`, `push.sh`), plus deploy/screenshot helpers. |
| `windows-build/` | Helpers to build the image under WSL on Windows and write it safely to a microSD card. |
| `sample-data/` | Mock bills for demos and screenshots. |

## Flash guide

**Back up first.** Keep the frame's original microSD card / firmware backup somewhere safe.
This is experimental and hardware-specific; it never writes the internal eMMC.

1. **Get the touch firmware from your own frame.** It's proprietary, so it is not in this repo.
   Follow [`frame-os/image/vendor/README.md`](frame-os/image/vendor/README.md) to extract `gsl_m86_hd.fw`
   from the stock `gslX680new.ko`, then `export PF1007L_TOUCH_FIRMWARE=/path/to/gsl_m86_hd.fw`.
2. **Build the image.**
   - macOS: see [`frame-os/image/README.md`](frame-os/image/README.md) (`frame-os/image/build.sh`).
   - Windows + WSL: copy `.env.example` to `.env`, set `PF_WORK` to a folder with ~70 GB free, then in WSL run
     `windows-build/setup-wsl.sh` once (Docker on a loop image + armv7 emulation), optionally
     `windows-build/fetch-pkgs.py` for the pinned kernel packages, then `windows-build/go-build.sh`.
     Output: `frame-os/image/out/pf1007l-sd.img` (3 GiB).
3. **Write the card.** On macOS use the guarded writer in the image guide. On Windows, from an elevated prompt:
   `python windows-build/write-card.py --card-bytes <exact size from query-disks.ps1> --letter <X> --label <LABEL>`
   (check mode), then the same with `--write`. It refuses any disk that is not the exact USB card you named,
   verifies the image hash, writes, reads it back and ejects.
4. **Boot and provision.** Put the card in the frame and boot. Use the USB gadget link from the image guide,
   connect Wi-Fi in the Omarchy network panel (never in a file), then on the frame:
   `bash port/frame/bootstrap.sh` and reboot. Bluetooth, speaker and auto-rotate are opt-in
   (see `frame-os/README.md`).
5. **Kiosk.** `pf-webview` shows one page full screen with no browser chrome. Install the dashboard with
   `desk-sender/deploy-dashboard.sh <frame-ip>`: it copies `dashboard/` to `~/.local/share/pf-dashboard/` and enables
   `pf-dashboard.service`, and the kiosk then opens `http://127.0.0.1:8085/`.

## How the desk PC sends data

```
 desk PC (Windows)                                  frame (Omarchy)
 ─────────────────                                  ───────────────
 your scripts / publish_frame.py
   ├─ data/usage.json     (percent, cycle start, reset time)
   ├─ data/cash.json      (balance, floor, payday)
   ├─ data/dues.json      (upcoming bills)
   ├─ data/projects.json  (reminder / project lines)
   └─ data/weather.json, events.json, health.json, ... (optional)
        │  only when a file changed
        ▼
 push.sh (in WSL) ── scp/ssh, key auth, pinned host key ──► ~/.local/share/pf-dashboard/data/
                                                             └─ pf-dashboard.service serves it on 127.0.0.1:8085
                                                                app.js re-reads every file (15-60 s)
```

- Nothing goes to the cloud. The frame's web server only listens on 127.0.0.1, and money numbers never leave your LAN.
- If the PC is off, the frame keeps the last values and the freshness dots turn stale.
- The frame is found by a fixed `FRAME_HOST`, or by its MAC prefix in the ARP table (`FRAME_MAC_PREFIX`).
- The JSON formats are exactly the MOCK files in `dashboard/data/` (each has a `_note` saying it is mock; drop that field in yours).

The included `publish_frame.py` writes the three text files for `dashboard-v1/` (usage from the Grok Bot app's local
usage cache, cash from your `bills.json` + `balance.json`, reminders from a text file). For the current dashboard,
write the same facts as the JSON files above into `DESK_DATA_JSON_DIR` and send each one with
`desk-sender/push.sh <frame-ip> data/<name>.json`.

Setup:

1. `cp .env.example .env` and fill it in.
2. In WSL, make an SSH key for the frame and add the public key to the frame user's `authorized_keys`;
   save the frame's host key line to `FRAME_KNOWN_HOSTS`.
3. Fonts: download Clash Display (600) and Satoshi (500) from Fontshare into `dashboard/fonts/` as
   `clash-display-600.woff2` and `satoshi-500.woff2` (not redistributed here; system fonts are used without them).
4. `cp dashboard/config.example.toml dashboard/config.toml` and set your city, coordinates, and `tz` if you are not in America/New_York. City and coordinates are for weather and sun times. `tz` is the IANA time zone for the clock and the night window.
5. Deploy once: `desk-sender/deploy-dashboard.sh <frame-ip>` (in WSL). It uses the MOCK data until you set `DESK_DATA_JSON_DIR`.
6. For v1: copy `desk-sender/data/*.example.*` to `bills.json`, `balance.json`, `reminders.txt`, then
   `python desk-sender/publish_frame.py --once` to test, and without `--once` to keep it running.

## Credits

The OS bring-up is the work of Paolo Rosson's
[ormarch-picture-frame](https://github.com/pangoleen/ormarch-picture-frame), which builds on
Wes Bos's photo-frame research and [Omarchy](https://omarchy.org). This repo adds the desk dashboard,
the desk-PC sender, Windows/WSL build helpers, and a few fixes.

## License

MIT, see [LICENSE](LICENSE). `frame-os/` keeps its upstream MIT notice. Vendor firmware and fonts are
not included; see [THIRD-PARTY.md](THIRD-PARTY.md).
