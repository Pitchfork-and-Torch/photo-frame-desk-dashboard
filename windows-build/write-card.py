#!/usr/bin/env python3
"""Write the PF1007L SD image to one USB card. Refuses every other disk."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _arg(name, default=None):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


# --card-bytes is REQUIRED: the exact size Windows reports for YOUR microSD card
# (run query-disks.ps1 and read "Size"). Every other disk is refused.
EXPECTED_SIZE = int(_arg("--card-bytes", "0"))
IMAGE_SIZE = 3221225472
IMAGE = _arg("--image", os.path.join(HERE, "..", "frame-os", "image", "out", "pf1007l-sd.img"))
SHA_FILE = IMAGE + ".sha256"
LOG = _arg("--log", os.path.join(HERE, "write-card.log"))
QUERY = os.path.join(HERE, "query-disks.ps1")
# The stock card's FAT32 volume label and the drive letter Windows gave it.
EXPECT_LETTER = _arg("--letter", "")
EXPECT_LABEL = _arg("--label", "")
CHUNK = 4 * 1024 * 1024

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
FILE_SHARE_READ = 0x1
FILE_SHARE_WRITE = 0x2
OPEN_EXISTING = 3
FILE_BEGIN = 0
FILE_FLAG_WRITE_THROUGH = 0x80000000
FILE_FLAG_NO_BUFFERING = 0x20000000
FSCTL_LOCK_VOLUME = 0x00090018
FSCTL_DISMOUNT_VOLUME = 0x00090020
IOCTL_STORAGE_EJECT_MEDIA = 0x002D4808
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
PAGE_READWRITE = 0x04

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateFileW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
    wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
]
kernel32.CreateFileW.restype = wintypes.HANDLE
kernel32.WriteFile.argtypes = [
    wintypes.HANDLE, wintypes.LPCVOID, wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID,
]
kernel32.WriteFile.restype = wintypes.BOOL
kernel32.ReadFile.argtypes = [
    wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID,
]
kernel32.ReadFile.restype = wintypes.BOOL
kernel32.DeviceIoControl.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
    wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID,
]
kernel32.DeviceIoControl.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.SetFilePointerEx.argtypes = [
    wintypes.HANDLE, ctypes.c_longlong, ctypes.POINTER(ctypes.c_longlong), wintypes.DWORD,
]
kernel32.SetFilePointerEx.restype = wintypes.BOOL
kernel32.FlushFileBuffers.argtypes = [wintypes.HANDLE]
kernel32.FlushFileBuffers.restype = wintypes.BOOL
kernel32.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
kernel32.VirtualAlloc.restype = ctypes.c_void_p
kernel32.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD]
kernel32.VirtualFree.restype = wintypes.BOOL


def bad_handle(h):
    if not h:
        return True
    value = int(h)
    return value in (-1, 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF)


def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8", newline="\n") as f:
        f.write(msg + "\n")


def die(msg):
    log("WRITE_FAIL " + msg)
    raise SystemExit(1)


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def query():
    raw = subprocess.check_output(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", QUERY],
        text=True,
    )
    return json.loads(raw)


def file_sha256(path):
    h = hashlib.sha256()
    done = 0
    with open(path, "rb") as f:
        while True:
            block = f.read(CHUNK)
            if not block:
                break
            h.update(block)
            done += len(block)
            if done % (CHUNK * 64) == 0:
                log(f"HASH {done // (1024 * 1024)} MiB")
    return h.hexdigest()


def select_disk(info):
    matches = []
    for disk in info["disks"]:
        name = (disk.get("FriendlyName") or "").upper()
        size = int(disk["Size"])
        bus = str(disk["BusType"]).upper()
        if any(x and x in name for x in (os.environ.get("WRITE_CARD_EXCLUDE") or "").upper().split(",")):
            continue
        if bus != "USB":
            continue
        if size != EXPECTED_SIZE:
            continue
        if disk["IsBoot"] or disk["IsSystem"]:
            continue
        if int(disk["LogicalSectorSize"]) != 512:
            continue
        if int(disk["Number"]) in (0, 1):
            continue
        matches.append(disk)
    if len(matches) != 1:
        die(f"expected exactly one USB disk of size {EXPECTED_SIZE}, found {len(matches)}: {matches}")
    disk = matches[0]
    number = int(disk["Number"])
    letters = []
    for part in info["parts"]:
        if int(part["DiskNumber"]) != number:
            continue
        letter = (part.get("DriveLetter") or "").strip()
        if letter and letter not in ("0", "None"):
            letters.append(letter)
    labels = []
    for vol in info["vols"]:
        letter = (vol.get("DriveLetter") or "").strip()
        if letter in letters:
            labels.append((letter, vol.get("FileSystemLabel") or "", vol.get("FileSystem") or ""))
    if labels != [(EXPECT_LETTER, EXPECT_LABEL, "FAT32")]:
        die(f"target volume is not {EXPECT_LETTER}: {EXPECT_LABEL} FAT32: {labels}")
    return disk, letters


def check_image():
    size = os.path.getsize(IMAGE)
    if size != IMAGE_SIZE or size % 512 != 0 or size > EXPECTED_SIZE:
        die(f"image size {size} is not the built 3221225472-byte image")
    with open(IMAGE, "rb") as f:
        head = f.read(8204)
    if head[510:512] != b"\x55\xaa":
        die("image has no MBR signature")
    if head[8196:8204] != b"eGON.BT0":
        die("image has no eGON.BT0 header at 8 KiB")
    pinned = open(SHA_FILE, encoding="utf-8").read().split()[0].lower()
    digest = file_sha256(IMAGE)
    if digest != pinned:
        die(f"image hash {digest} != {pinned}")
    return digest


def ioctl(handle, code):
    returned = wintypes.DWORD(0)
    ok = kernel32.DeviceIoControl(handle, code, None, 0, None, 0, ctypes.byref(returned), None)
    if not ok:
        err = ctypes.get_last_error()
        raise OSError(err, f"ioctl {code:#x} err={err}")


def open_dev(path, write, unbuffered):
    access = (GENERIC_READ | GENERIC_WRITE) if write else GENERIC_READ
    flags = 0
    if unbuffered:
        flags = FILE_FLAG_NO_BUFFERING | (FILE_FLAG_WRITE_THROUGH if write else 0)
    handle = kernel32.CreateFileW(
        path, access, FILE_SHARE_READ | FILE_SHARE_WRITE,
        None, OPEN_EXISTING, flags, None,
    )
    if bad_handle(handle):
        err = ctypes.get_last_error()
        die(f"open {path} err={err}")
    return handle


def xfer(handle, buf, data, write):
    n = len(data)
    if n % 512 != 0:
        die(f"transfer length {n} is not a sector multiple")
    if write:
        ctypes.memmove(buf, data, n)
    moved = wintypes.DWORD(0)
    fn = kernel32.WriteFile if write else kernel32.ReadFile
    ok = fn(handle, ctypes.c_void_p(buf), n, ctypes.byref(moved), None)
    if not ok or moved.value != n:
        err = ctypes.get_last_error()
        die(f"{'write' if write else 'read'} err={err} moved={moved.value} n={n}")
    if not write:
        return ctypes.string_at(buf, n)
    return None


def write_card(number, letters, digest):
    holds = []
    for letter in letters:
        handle = open_dev(rf"\\.\{letter}:", write=True, unbuffered=False)
        try:
            ioctl(handle, FSCTL_LOCK_VOLUME)
            ioctl(handle, FSCTL_DISMOUNT_VOLUME)
        except OSError as exc:
            die(f"dismount {letter}: {exc}")
        holds.append(handle)
        log(f"DISMOUNT {letter}")
    buf = kernel32.VirtualAlloc(None, CHUNK, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    if not buf:
        die(f"VirtualAlloc err={ctypes.get_last_error()}")
    physical = rf"\\.\PhysicalDrive{number}"
    out = open_dev(physical, write=True, unbuffered=True)
    log(f"WRITE_START {physical}")
    done = 0
    try:
        with open(IMAGE, "rb") as src:
            while True:
                block = src.read(CHUNK)
                if not block:
                    break
                xfer(out, buf, block, write=True)
                done += len(block)
                if done % (CHUNK * 32) == 0 or done == IMAGE_SIZE:
                    log(f"WRITE {done // (1024 * 1024)} MiB")
        if done != IMAGE_SIZE:
            die(f"wrote {done} bytes, expected {IMAGE_SIZE}")
        if not kernel32.FlushFileBuffers(out):
            die(f"flush err={ctypes.get_last_error()}")
    finally:
        kernel32.CloseHandle(out)
    log("WRITE_FLUSHED")
    reader = open_dev(physical, write=False, unbuffered=True)
    newpos = ctypes.c_longlong()
    if not kernel32.SetFilePointerEx(reader, 0, ctypes.byref(newpos), FILE_BEGIN):
        die(f"seek err={ctypes.get_last_error()}")
    hasher = hashlib.sha256()
    done = 0
    try:
        while done < IMAGE_SIZE:
            n = min(CHUNK, IMAGE_SIZE - done)
            block = xfer(reader, buf, b"\x00" * n, write=False)
            hasher.update(block)
            done += n
            if done % (CHUNK * 32) == 0 or done == IMAGE_SIZE:
                log(f"READ {done // (1024 * 1024)} MiB")
    finally:
        kernel32.CloseHandle(reader)
        kernel32.VirtualFree(buf, 0, 0x8000)
        for handle in holds:
            kernel32.CloseHandle(handle)
    got = hasher.hexdigest()
    if got != digest:
        die(f"readback {got} != image {digest}")
    log(f"READBACK_OK {got}")
    eject = open_dev(physical, write=True, unbuffered=False)
    try:
        ioctl(eject, IOCTL_STORAGE_EJECT_MEDIA)
        log("EJECT_OK")
    except OSError as exc:
        log(f"EJECT_FAIL {exc}")
    finally:
        kernel32.CloseHandle(eject)
    log("WRITE_OK")


def main():
    write = "--write" in sys.argv
    if EXPECTED_SIZE <= 0:
        die("pass --card-bytes <exact size of your card in bytes>")
    if not EXPECT_LETTER or not EXPECT_LABEL:
        die("pass --letter <drive letter> and --label <volume label>")
    if write:
        with open(LOG, "w", encoding="utf-8", newline="\n") as f:
            f.write("")
    else:
        # Check mode still records the decision. Do not truncate a live write log.
        pass
    if write and not is_admin():
        die("not elevated")
    info = query()
    disk, letters = select_disk(info)
    number = int(disk["Number"])
    log(
        f"TARGET disk={number} bus={disk['BusType']} size={disk['Size']} "
        f"boot={disk['IsBoot']} system={disk['IsSystem']} letters={letters}"
    )
    digest = check_image()
    log(f"IMAGE_OK {IMAGE_SIZE} {digest}")
    if not write:
        log("CHECK_OK")
        return
    # Re-query immediately before the first byte.
    info2 = query()
    disk2, letters2 = select_disk(info2)
    if int(disk2["Number"]) != number or letters2 != letters:
        die(f"disk identity changed from {number}/{letters} to {disk2['Number']}/{letters2}")
    write_card(number, letters, digest)


if __name__ == "__main__":
    main()
