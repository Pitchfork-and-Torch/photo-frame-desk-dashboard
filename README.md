# Photo Frame Desk Dashboard

A ~$50 Amazon digital photo frame, flashed with **Omarchy Linux** (Arch Linux ARM + Hyprland),
turned into an always-on desk dashboard. The frame just shows a full-screen web page; the desk PC
does the thinking and pushes a few small text files to it over SSH on the local network.

What the screen shows (`dashboard-v1/`):

- **DESK / ON THIS FRAME** header with a live clock and a LOCAL / LIVE badge
- **Grok Bot usage**: percent of the plan used, a bar, and when it resets
- **01 Cash**: status word, next payday, balance and floor ("Waiting on the desk." until the PC sends data)
- **02 Due**: the bills due before payday
- **03 Projects / reminders**: up to four short lines
- **04 Desk**: whether usage and cash are live or stale

`dashboard/` is v2, a work-in-progress redesign: a "next up" hero, usage ring with pacing,
a 14-day bill/payday strip, release countdowns, night mode, burn-in shift and a privacy mask (press `P`).

![Dashboard screenshot](docs/img/dashboard.png)
<!-- screenshot placeholder: add docs/img/dashboard.png, taken with mock data -->

> Every bill, balance and reminder in this repo is **mock data**.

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
| `dashboard-v1/` | The dashboard in the video: one HTML file + CSS, reads `usage.txt`, `cash.txt`, `reminders.txt`. Ships with mock files. |
| `dashboard/` | v2 redesign (reads `data/*.json`; mock data included). |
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
5. **Kiosk.** `pf-webview` shows one page full screen with no browser chrome. Point it at
   `~/.local/share/pf-dashboard/index.html`.

## How the desk PC sends data

```
 desk PC (Windows)                               frame (Omarchy)
 ─────────────────                               ───────────────
 publish_frame.py  every 45 s
   ├─ usage.txt      ← Grok Bot app's local usage cache (percent + reset time only)
   ├─ cash.txt       ← your desk-sender/data/bills.json + balance.json
   └─ reminders.txt  ← your desk-sender/data/reminders.txt
        │  only when a file changed
        ▼
 push.sh (in WSL)  ── scp/ssh, key auth, pinned host key ──►  ~/.local/share/pf-dashboard/*.txt
                                                               └─ index.html re-reads them (15-60 s)
```

- Nothing goes to the cloud. Money numbers never leave your LAN and are never written to the log.
- If the PC is off, the frame keeps the last values and shows "stale" / "Waiting on the desk."
- The frame is found by a fixed `FRAME_HOST`, or by its MAC prefix in the ARP table (`FRAME_MAC_PREFIX`).

Setup:

1. `cp .env.example .env` and fill it in.
2. In WSL, make an SSH key for the frame and add the public key to the frame user's `authorized_keys`;
   save the frame's host key line to `FRAME_KNOWN_HOSTS`.
3. Copy `desk-sender/data/*.example.*` to `bills.json`, `balance.json`, `reminders.txt` and edit them.
4. Deploy the page once: `desk-sender/deploy.sh <frame-ip>` (in WSL).
5. Run `python desk-sender/publish_frame.py --once` to test, then without `--once` to keep it running.

## Credits

The OS bring-up is the work of Paolo Rosson's
[ormarch-picture-frame](https://github.com/pangoleen/ormarch-picture-frame), which builds on
Wes Bos's photo-frame research and [Omarchy](https://omarchy.org). This repo adds the desk dashboard,
the desk-PC sender, Windows/WSL build helpers, and a few fixes.

## License

MIT, see [LICENSE](LICENSE). `frame-os/` keeps its upstream MIT notice. Vendor firmware and fonts are
not included; see [THIRD-PARTY.md](THIRD-PARTY.md).
