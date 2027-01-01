#!/usr/bin/env python3
"""Guard: every assets/ reference in PWA entry HTML must exist on disk,
and must not be an absolute /assets/ path (breaks on project Pages)."""
import re, sys
from pathlib import Path

root = Path(__file__).resolve().parent
docs = root / "docs" if (root / "docs").is_dir() else root
entries = [
    "shop.html", "mobile.html", "owner.html", "seller.html",
    "customer/index.html", "manager/index.html",
    "seller/index.html", "warehouseman/index.html",
]
bad = []
for rel in entries:
    f = docs / rel
    if not f.exists():
        bad.append(f"{rel}: entry file missing")
        continue
    for ref in re.findall(r'(?:src|href)="([^"]*assets/[^"]+)"', f.read_text(encoding="utf-8")):
        if ref.startswith("/assets/"):
            bad.append(f"{rel}: absolute path {ref}")
        target = (f.parent / ref.split("#")[0].split("?")[0]).resolve()
        if not target.exists():
            bad.append(f"{rel}: missing {ref}")
if bad:
    print("PWA asset check FAILED:")
    print("\n".join(bad))
    sys.exit(1)
print("PWA asset check OK")
