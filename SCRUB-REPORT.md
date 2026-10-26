# Scrub report

Prepared 2026-10-26 from private working folders on the build PC. The originals were copied, never moved,
and nothing in them was changed or deleted. No secret values appear in this report.

## Sources

| Public path | Came from |
|---|---|
| `frame-os/` | the local ormarch-picture-frame checkout: `git archive HEAD`, so only tracked files (upstream `.gitignore` already excludes dumps, images, secrets, vendor blobs) |
| `frame-os/patches/` | the one local commit on top of upstream |
| `dashboard/` | the dashboard running on the frame, copied read-only over SSH on 2026-10-26 (code, config, `pf-dashboard.service`) |
| `dashboard-v1/` | the v1 backup in the desk dashboard working folder |
| `desk-sender/` | rewritten from the private publisher and deploy scripts |
| `windows-build/` | the Windows/WSL build helpers, generalized |

## Replaced or removed, by category

| Category | What was done |
|---|---|
| Usernames and home paths | Windows user profile paths, the WSL username, and the home folder in SSH key paths replaced by `.env` settings (`WSL_USER`, `FRAME_SSH_KEY`, `DESK_STATE_DIR`, `PF_WORK`) with generic examples. |
| Private IPs | The frame's LAN address (hard-coded in 4 scripts and a cached `frame-ip.txt`) replaced by `FRAME_HOST` / `FRAME_SUBNET` (example `192.168.1.50`). The upstream USB-link address `10.55.0.1` is part of the public upstream design and was kept. |
| MAC addresses | The frame Wi-Fi MAC prefix used for discovery replaced by `FRAME_MAC_PREFIX` (example `AA-BB-CC`). Upstream's locally administered USB-gadget MACs (`02:50:46:...`) are public upstream values and were kept. |
| Location | Real city name and latitude/longitude in `config.toml` and `app.js` defaults replaced by a generic example (`Your City`, 40.7128, -74.0060). `config.toml` is now `config.example.toml` and the real file name is gitignored. |
| Money data | Real `cash.txt`, `usage.txt`, `reminders.txt` not copied. The link to a private finance ledger/skill and a real bank name were removed; the sender now reads a local `bills.json` + `balance.json` (gitignored). All bills, balances and paydays in the repo are mock data (`sample-data/`, `*.example.*`, `dashboard/data/`, `dashboard-v1/*.txt`). |
| Reminders / project names | Hard-coded private project lines in `dashboard-v1/index.html` replaced with neutral sample reminders. |
| Wi-Fi | Two helper scripts that read the network name and passphrase from Windows and wrote them to the frame were left out entirely. No SSID or passphrase is in the repo. |
| SSH keys / host keys | Private key, `known_hosts` and the image's `secrets/` folder not copied. Scripts read their paths from `.env`. |
| Identity | GitHub numeric no-reply address removed from the patch header (author shown as `Pitchfork-and-Torch`). A private bring-up notes file added by the local commit was dropped. |
| Device-specific values | The exact byte size of the personal microSD card, the drive letter, and the brand names of the PC's other disks in `write-card.py` replaced by required command-line arguments / an optional env exclude list. |
| Logs, caches, history | Not copied: `*.log`, `publish.log`, `publisher.pid`, `__pycache__`, `.git` history (fresh repo with one commit), the 60 GB Docker loop image, build `work/`/`cache/`/`out/` trees, `refs/` clones. |
| Screenshot | `before-v1.png` (shows real figures) not copied; `docs/img/` holds a placeholder note. |

## Left out on purpose (obtain from vendor / build yourself)

- Silead touch firmware `gsl_m86_hd.fw` and the stock `gslX680new.ko` module: proprietary vendor files.
- AIC8800 Wi-Fi/BT firmware blobs and compiled `.ko` modules: fetched/built at build time.
- Prebuilt SD image (`pf1007l-sd.img`) and U-Boot binaries: contain vendor firmware and the device host key.
- Arch Linux ARM rootfs tarball and kernel packages: downloaded by the build.
- Raw device dumps / eMMC backups: contain serials, MACs and Wi-Fi credentials.
- Dashboard fonts (Clash Display, Satoshi): free from Fontshare, not redistributed.
- One-off bring-up probe scripts and their logs (`bot-*.sh`, `step-*.sh`, `wifi-*.sh`, etc.): interactive debugging against one specific device; nothing reusable beyond what upstream already documents.

## Scans run on the final tree

- Pattern scan (ripgrep): PC username, GPU model, `PRIVATE` bot names, bank/finance tool names, the real city and coordinates,
  personal domains and handles, the frame's LAN IP and MAC prefix, Windows user paths, emails, IPv4, MACs, and key formats
  (`AKIA…`, `sk-…`, `ghp_…`, `xox…`, PEM private keys, `ssh-ed25519/ssh-rsa AAAA…`). Remaining hits are upstream public text only
  (e.g. "back porch" timing terms, "keep backups private" advice, public maintainer emails in upstream research notes,
  the upstream `10.55.0.x` USB link, `127.0.0.1`).
- gitleaks: see the result line at the bottom of this file.

**gitleaks 8.30.1** (`gitleaks dir`, redacted) on the final folder: no leaks found (~1.42 MB scanned). Run `gitleaks git` again after any edit, before publishing.

## Update 2026-10-26: current dashboard from the frame

Copied read-only from the frame over SSH/scp with the existing key and pinned host key: `index.html`, `desk.css`,
`app.js`, `config.toml`, `data/*.json` and the user unit `pf-dashboard.service`. Nothing on the frame was written,
restarted or changed. Two font files were copied too, only to render the screenshot; they are not in the repo.

| Category | What was done |
|---|---|
| Location | Real city and coordinates in `app.js` defaults and `config.toml` replaced with `Your City` / 40.7128, -74.0060; `config.toml` shipped only as `config.example.toml`. |
| Money, bills, reminders, PC health, usage | The frame's real `data/*.json` were used only to read the field names (values never printed or shipped). Every file in `dashboard/data/` is new MOCK data with a `_note` field saying so; bill names are prefixed `MOCK`; reminders are neutral samples. |
| Text files on the frame | `cash.txt`, `money.txt`, `reminders.txt`, `usage.txt` not copied. |
| Service unit | `pf-dashboard.service` has no personal data (binds 127.0.0.1:8085, `%h` path); shipped as-is in `dashboard/systemd/`. |
| Screenshot | `docs/img/dashboard-mock.png` rendered headless at 1280x800 from the scrubbed `dashboard/` and MOCK data. No photo or capture of the real frame is used. |
| Fonts | Clash Display / Satoshi not redistributed (still gitignored; listed in THIRD-PARTY.md). |

The older v2 snapshot in `dashboard/` was replaced by this newer version from the frame (same layout, later iteration).
