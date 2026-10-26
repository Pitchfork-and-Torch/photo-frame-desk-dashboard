from pathlib import Path
import os, sys
p = Path(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frame-os", "image", "build.sh"))
t = p.read_text(encoding="utf-8")
old = "free_gib() { df -g \"$HERE\" | awk 'NR==2 {print $4}'; }"
new = "free_gib() { df -B1 \"$HERE\" | awk 'NR==2 {print int($4/1024/1024/1024)}'; }"
if old not in t:
    raise SystemExit("free_gib pattern missing")
t = t.replace(old, new, 1)
count = t.count("stat -f %z")
if count < 1:
    raise SystemExit("no stat -f")
t = t.replace("stat -f %z", "stat -c %s")
p.write_bytes(t.encode("utf-8"))
print("patched stat", count)
