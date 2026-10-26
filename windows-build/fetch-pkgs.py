#!/usr/bin/env python3
"""Parallel range download of the two pinned ALARM packages from the one mirror that still has them."""
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://mirror.iscas.ac.cn/archlinuxarm/armv7h/core"
OUT = os.environ.get("PF_PKGCACHE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frame-os", "refs", "kernel", "pkgcache")
FILES = [
    "linux-armv7-headers-7.2.10-1-armv7h.pkg.tar.xz",
    "linux-armv7-7.2.10-1-armv7h.pkg.tar.xz",
    "linux-armv7-headers-7.2.10-1-armv7h.pkg.tar.xz.sig",
    "linux-armv7-7.2.10-1-armv7h.pkg.tar.xz.sig",
]
PARTS = 8


def download(name):
    url = BASE + "/" + name
    dest = os.path.join(OUT, name)
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "pf1007l"})
    with urllib.request.urlopen(req, timeout=30) as r:
        size = int(r.headers["Content-Length"])
        ar = r.headers.get("Accept-Ranges", "")
    if size < 4096 or "bytes" not in ar:
        urllib.request.urlretrieve(url, dest)
        print(f"SMALL {name} {os.path.getsize(dest)}", flush=True)
        return
    with open(dest, "wb") as f:
        f.truncate(size)
    chunk = (size + PARTS - 1) // PARTS

    def grab(i):
        start = i * chunk
        if start >= size:
            return
        end = min(size - 1, (i + 1) * chunk - 1)
        rq = urllib.request.Request(
            url,
            headers={"Range": f"bytes={start}-{end}", "User-Agent": "pf1007l"},
        )
        with urllib.request.urlopen(rq, timeout=180) as r:
            data = r.read()
        expect = end - start + 1
        if len(data) != expect:
            raise SystemExit(f"short {name} part {i}: {len(data)} != {expect}")
        with open(dest, "r+b") as f:
            f.seek(start)
            f.write(data)
        print(f"PART {name} {i} ok", flush=True)

    with ThreadPoolExecutor(max_workers=PARTS) as ex:
        list(ex.map(grab, range(PARTS)))
    got = os.path.getsize(dest)
    if got != size:
        raise SystemExit(f"size {name}: {got} != {size}")
    print(f"DONE {name} {got}", flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or FILES
    for name in names:
        download(name)


if __name__ == "__main__":
    main()
