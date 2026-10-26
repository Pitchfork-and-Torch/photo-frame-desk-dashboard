#!/usr/bin/env python3
"""Apply the PF1007L's low-overhead Hyprland display settings.

The 800x1280 panel is mounted rotated.  A 1.6 compositor scale and 2x GTK
scale leave a 500x800 logical desktop, which is needlessly large for this
owner's use.  This keeps the measured transform and uses 1.25x / 1x instead.
Animations are disabled to reduce compositor work on the Mali-400.
"""

from pathlib import Path


home = Path.home()
monitors = home / ".config/hypr/monitors.lua"
look = home / ".config/hypr/looknfeel.lua"


def replace_once(path: Path, old: str, new: str, backup_suffix: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"expected setting not found in {path}: {old!r}")
    backup = path.with_name(path.name + backup_suffix)
    if not backup.exists():
        backup.write_text(text)
    path.write_text(text.replace(old, new, 1))


def replace_first(path: Path, candidates: list[str], new: str, backup_suffix: str) -> None:
    text = path.read_text()
    if new in text:
        return
    for old in candidates:
        if old not in text:
            continue
        backup = path.with_name(path.name + backup_suffix)
        if not backup.exists():
            backup.write_text(text)
        path.write_text(text.replace(old, new, 1))
        return
    raise SystemExit(f"expected setting not found in {path}: {candidates!r}")


# Pinned Omarchy quattro now ships scale "auto". Older trees used 1.6.
replace_first(
    monitors,
    [
        'local omarchy_monitor_scale = "auto"',
        "local omarchy_monitor_scale = 1.6",
    ],
    "local omarchy_monitor_scale = 1.25",
    ".before-frame-performance",
)
replace_once(monitors, "local omarchy_gdk_scale = 2", "local omarchy_gdk_scale = 1", ".before-frame-performance")

monitor_line = 'hl.monitor({ output = "", mode = "preferred", position = "auto", scale = omarchy_monitor_scale })'
rotated = 'hl.monitor({ output = "", mode = "preferred", position = "auto", scale = omarchy_monitor_scale, transform = 3 })'
monitor_text = monitors.read_text()
if "transform = 3" not in monitor_text:
    if monitor_line not in monitor_text:
        raise SystemExit(f"expected monitor line not found in {monitors}")
    monitors.write_text(monitor_text.replace(monitor_line, rotated, 1))

touch = home / ".config/hypr/input.lua"
touch_marker = "-- PF1007L touch map"
touch_text = touch.read_text()
if touch_marker not in touch_text:
    backup = touch.with_name(touch.name + ".before-frame-performance")
    if not backup.exists():
        backup.write_text(touch_text)
    touch.write_text(
        touch_text
        + "\n"
        + touch_marker
        + " (E050): panel transform 3, touch transform 6\n"
        + "hl.config({\n"
        + "  input = {\n"
        + '    touchdevice = { transform = 6, output = "DSI-1" },\n'
        + "  },\n"
        + "})\n"
    )

marker = "-- PF1007L low-overhead rendering"
look_text = look.read_text()
if marker not in look_text:
    backup = look.with_name(look.name + ".before-frame-performance")
    if not backup.exists():
        backup.write_text(look_text)
    look.write_text(
        look_text
        + "\n"
        + marker
        + "\nhl.config({\n  animations = { enabled = false },\n  decoration = { blur = { enabled = false }, shadow = { enabled = false } },\n})\n"
    )

tear_marker = "-- PF1007L tear fix test"
look_text = look.read_text()
if tear_marker not in look_text:
    look.write_text(
        look_text
        + "\n"
        + tear_marker
        + " (E057): full repaint each frame; rotation already composites.\n"
        + "hl.config({\n  debug = { damage_tracking = 0 },\n})\n"
    )
