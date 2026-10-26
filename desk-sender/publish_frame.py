"""Push desk files to the photo frame while this PC stays on.

usage.txt      Grok Bot plan usage (percent and reset time only).
cash.txt       A short money card built from YOUR local bills.json + balance.json.
reminders.txt  Up to four lines from a local reminders.txt.

The PC does the thinking; the frame only displays three small text files.
Nothing is uploaded anywhere except to the frame over SSH on your LAN.
Logs never include money amounts.

Configure with environment variables or a .env file next to this script
(see ../.env.example). Windows + WSL is the tested setup; the SSH push
runs inside WSL via push.sh.
"""
import ctypes
import json
import os
import re
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))


def load_dotenv():
    for path in (os.path.join(HERE, ".env"), os.path.join(HERE, "..", ".env")):
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip().strip('"'))


load_dotenv()

ROOT = os.environ.get("DESK_STATE_DIR") or os.path.join(HERE, "state")
DATA = os.environ.get("DESK_DATA_DIR") or os.path.join(HERE, "data")
os.makedirs(ROOT, exist_ok=True)
PID_PATH = os.path.join(ROOT, "publisher.pid")
IP_PATH = os.path.join(ROOT, "frame-ip.txt")
LOG_PATH = os.path.join(ROOT, "publish.log")
PUSH_SH = os.environ.get("FRAME_PUSH_SH_WSL") or "/mnt/c/path/to/repo/desk-sender/push.sh"
WSL_DISTRO = os.environ.get("WSL_DISTRO") or "Ubuntu"
WSL_USER = os.environ.get("WSL_USER") or "user"
TZ = ZoneInfo(os.environ.get("DESK_TZ") or "America/New_York")
SUBNET = os.environ.get("FRAME_SUBNET") or "192.168.1"
MAC_PREFIX = (os.environ.get("FRAME_MAC_PREFIX") or "").upper().replace(":", "-")
IP_RE = re.compile(re.escape(SUBNET) + r"\.(\d{1,3})$")
FILES = ("usage.txt", "cash.txt", "reminders.txt")


def log(msg):
    try:
        if os.path.isfile(LOG_PATH) and os.path.getsize(LOG_PATH) > 100000:
            os.replace(LOG_PATH, LOG_PATH + ".1")
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_PATH, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"{stamp} {msg}\n")
    except OSError:
        pass


def pid_alive(pid):
    if pid <= 0:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    # On Windows os.kill(pid, 0) terminates the process. Query only.
    handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
    if not handle:
        return False
    ctypes.windll.kernel32.CloseHandle(handle)
    return True


def already_running():
    try:
        with open(PID_PATH, "r", encoding="utf-8") as handle:
            pid = int(handle.read().strip())
    except (OSError, ValueError):
        return False
    if pid == os.getpid():
        return False
    return pid_alive(pid)


def claim():
    with open(PID_PATH, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(str(os.getpid()))


# ---- usage --------------------------------------------------------------------

def usage_dir():
    custom = os.environ.get("GROK_USAGE_DIR")
    if custom:
        return custom
    appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(appdata, "Grok Bot", "sand-client-persistence")


def read_usage():
    """Find the small cached usage reading the Grok Bot desktop app keeps locally.

    Only percentUsed, nextResetMs, readAtMs and expiresAtMs are read.
    """
    root = usage_dir()
    if not os.path.isdir(root):
        return None
    for name in os.listdir(root):
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        try:
            if os.path.getsize(path) > 8000:
                continue
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
        except OSError:
            continue
        if "percentUsed" not in text:
            continue
        try:
            data = json.loads(text)
            usage = data["value"]["reading"]["usage"]
            percent = float(usage["percentUsed"])
            reset_ms = int(usage["nextResetMs"])
            read_at = int(data["value"]["reading"]["readAtMs"])
            expires = int(data["value"]["expiresAtMs"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            continue
        return percent, reset_ms, read_at, expires
    return None


def format_reset(ms):
    dt = datetime.fromtimestamp(ms / 1000, TZ)
    hour = dt.hour % 12 or 12
    ap = "AM" if dt.hour < 12 else "PM"
    return f"Resets {dt.strftime('%a')} {dt.strftime('%b')} {dt.day}, {hour}:{dt.minute:02d} {ap}"


def render_usage():
    row = read_usage()
    if row is None:
        return "--\nWaiting on the desk.\nmissing\n"
    percent, reset_ms, _read_at, expires = row
    shown = min(100.0, max(0.0, round(percent, 1)))
    state = "live" if time.time() * 1000 <= expires else "stale"
    return f"{shown:.1f}\n{format_reset(reset_ms)}\n{state}\n"


# ---- cash ---------------------------------------------------------------------
# data/bills.json   : {"items": [{"name": "Rent", "amount": 1200, "due": "2026-11-01"}, ...],
#                      "payday": "2026-11-06", "payday_every_days": 14, "floor": 500}
# data/balance.json : {"checking": 2345.67, "as_of": "2026-10-26"}   (gitignored; you fill it)

def money(n):
    return f"${n:,.2f}"


def _load(name):
    path = os.path.join(DATA, name)
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def next_payday(bills, today):
    raw = bills.get("payday")
    if not raw:
        return today + timedelta(days=14)
    pay = date.fromisoformat(str(raw)[:10])
    every = int(bills.get("payday_every_days") or 14)
    while pay < today:
        pay += timedelta(days=every)
    return pay


def render_cash():
    try:
        return _render_cash()
    except Exception:
        log("cash error")
        return "WAITING\nPaycheck waiting\nChecking waiting\nFloor waiting\nstale\n"


def _render_cash():
    bills = _load("bills.json") or {"items": []}
    bal = _load("balance.json") or {}
    today = datetime.now(TZ).date()
    nxt = next_payday(bills, today)
    horizon = nxt + timedelta(days=6)
    as_of = bal.get("as_of")
    as_of = date.fromisoformat(as_of[:10]) if isinstance(as_of, str) else None
    stale = as_of is None or (today - as_of).days > 2
    checking = bal.get("checking")
    floor = bills.get("floor")
    dues = []
    for item in bills.get("items") or []:
        due = date.fromisoformat(str(item["due"])[:10])
        if due < today or due > horizon:
            continue
        amt = item.get("amount")
        label = f"{due.isoformat()} {item.get('name') or 'Bill'}"
        dues.append((due, label + (f" {money(float(amt))}" if amt is not None else ""), amt))
    dues.sort(key=lambda row: row[0])
    if checking is None:
        status, check_line = "WAITING", "Checking waiting"
    elif stale:
        status, check_line = "STALE", "Checking stale"
    else:
        owed = sum(float(a) for _d, _l, a in dues if a is not None)
        unknown = any(a is None for _d, _l, a in dues)
        left = float(checking) - owed
        status = "SET ASIDE" if unknown or left < float(floor or 0) else "GREEN"
        check_line = "Checking " + money(float(checking))
    lines = [
        status,
        f"Paycheck {nxt.strftime('%b')} {nxt.day}",
        check_line,
        "Floor waiting" if floor is None else "Floor " + money(float(floor)),
    ]
    lines += [label for _d, label, _a in dues[:3]]
    note = bills.get("note")
    if note:
        lines.append("Note: " + str(note)[:40])
    lines.append("stale" if stale or status in ("WAITING", "STALE") else "live")
    return "\n".join(lines) + "\n"


# ---- reminders ----------------------------------------------------------------

def read_reminders():
    path = os.path.join(DATA, "reminders.txt")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            rows = [line.strip() for line in handle.read().replace("\r", "").split("\n")]
    except OSError:
        rows = []
    rows = [line for line in rows if line][:4] or ["Waiting on the desk."]
    return "\n".join(rows) + "\n"


def write_local(name, text):
    if name not in FILES:
        raise ValueError(name)
    path = os.path.join(ROOT, name)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    os.replace(tmp, path)


def safe_log(name, text):
    rows = [line for line in text.splitlines() if line]
    if name == "usage.txt":
        return "usage " + " | ".join(rows)
    if name == "cash.txt":
        return f"cash {rows[0] if rows else '?'} | {rows[1] if len(rows) > 1 else ''} | {rows[-1] if rows else ''}"
    if name == "reminders.txt":
        return f"reminders {len(rows)} lines"
    return name


# ---- finding the frame on the LAN ---------------------------------------------

def valid_ip(ip):
    match = IP_RE.match(ip or "")
    return bool(match) and 1 <= int(match.group(1)) <= 254


def read_ip():
    fixed = os.environ.get("FRAME_HOST")
    if fixed and valid_ip(fixed):
        return fixed
    try:
        with open(IP_PATH, "r", encoding="utf-8") as handle:
            ip = handle.read().strip()
    except OSError:
        return ""
    return ip if valid_ip(ip) else ""


def save_ip(ip):
    if valid_ip(ip):
        with open(IP_PATH, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(ip + "\n")


def neighbors():
    """IPs from the Windows ARP table whose MAC starts with FRAME_MAC_PREFIX."""
    if not MAC_PREFIX or os.name != "nt":
        return []
    script = "Get-NetNeighbor -AddressFamily IPv4 | ForEach-Object { '{0} {1}' -f $_.IPAddress, $_.LinkLayerAddress }"
    try:
        proc = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                              capture_output=True, text=True, timeout=25)
    except (OSError, subprocess.TimeoutExpired):
        return []
    rows = []
    for line in (proc.stdout or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and valid_ip(parts[0]) and parts[1].upper().replace(":", "-").startswith(MAC_PREFIX):
            rows.append(parts[0])
    return rows


def sweep():
    from concurrent.futures import ThreadPoolExecutor

    def one(n):
        try:
            subprocess.run(["ping", "-n", "1", "-w", "300", f"{SUBNET}.{n}"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            pass

    with ThreadPoolExecutor(max_workers=32) as pool:
        list(pool.map(one, range(1, 255)))


def remote(ip, name):
    if not valid_ip(ip) or name not in FILES + ("ping",):
        return False
    cmd = ["wsl.exe", "-d", WSL_DISTRO, "-u", WSL_USER, "--", "sh", PUSH_SH, ip, name]
    if os.name != "nt":
        cmd = ["sh", os.path.join(HERE, "push.sh"), ip, name]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    if proc.returncode != 0:
        safe = [line[:180] for line in (proc.stderr or "").splitlines()
                if "ssh-" not in line and "AAAA" not in line and "$" not in line]
        if safe:
            log("ssh " + " ".join(safe)[:240])
        return False
    return True


def find_frame(allow_sweep):
    last = read_ip()
    if last and remote(last, "ping"):
        return last
    for ip in neighbors():
        if ip != last and remote(ip, "ping"):
            save_ip(ip)
            return ip
    if allow_sweep and MAC_PREFIX:
        sweep()
        for ip in neighbors():
            if remote(ip, "ping"):
                save_ip(ip)
                return ip
    return ""


def loop():
    if already_running():
        log("already running")
        return
    claim()
    log("started")
    last, failed, tried = {}, {}, {}
    while True:
        try:
            bundle = {"usage.txt": render_usage(), "cash.txt": render_cash(), "reminders.txt": read_reminders()}
            for name, text in bundle.items():
                write_local(name, text)
            now = time.time()
            due_names = [n for n, t in bundle.items()
                         if t != last.get(n) or (failed.get(n) and now - tried.get(n, 0) > 900)]
            if due_names:
                ip = find_frame(allow_sweep=any(failed.values()))
                if not ip:
                    for name in due_names:
                        failed[name], tried[name] = True, now
                    log("push failed")
                else:
                    save_ip(ip)
                    for name in due_names:
                        tried[name] = now
                        if remote(ip, name):
                            if bundle[name] != last.get(name):
                                log("pushed " + safe_log(name, bundle[name]))
                            last[name], failed[name] = bundle[name], False
                        else:
                            failed[name] = True
                            log("push failed " + name)
        except Exception:
            log("error")
        time.sleep(45)


def main():
    usage, cash, reminders = render_usage(), render_cash(), read_reminders()
    write_local("usage.txt", usage)
    write_local("cash.txt", cash)
    write_local("reminders.txt", reminders)
    if "--once" in sys.argv:
        for name, text in (("usage.txt", usage), ("cash.txt", cash), ("reminders.txt", reminders)):
            sys.stdout.write(safe_log(name, text) + "\n")
        return
    loop()


if __name__ == "__main__":
    main()
