"""Rebuild sf0.b64..sf5.b64 from sf{i}_{k}.b64 parts."""
from pathlib import Path
base = Path(__file__).resolve().parent
for i in range(6):
    parts = []
    for k in range(8):
        p = base / f"sf{i}_{k}.b64"
        if not p.exists():
            break
        parts.append(p.read_text().strip())
    if parts:
        (base / f"sf{i}.b64").write_text("".join(parts) + "\n")
        print("wrote sf%s.b64 (%s chars)" % (i, sum(len(x) for x in parts)))
