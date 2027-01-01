#!/usr/bin/env python3
"""Guard: PWA entry HTML references must resolve on disk.

Checks, for every entry page (root .html and subdirectory index.html):
- every relative src/href resolves to an existing file;
- no absolute /assets/ path (breaks on project GitHub Pages subpath);
- runtime relative references the apps fetch from their own directory
  (icons/molido.svg logo, <app>-update.json version feed) exist there too,
  since subdirectory entries resolve them inside the subdirectory.
"""
import re, sys
from pathlib import Path
from urllib.parse import urlparse, unquote

root = Path(__file__).resolve().parent.parent
docs = root / "docs" if (root / "docs").is_dir() else root
entries = [
    "shop.html", "mobile.html", "owner.html", "seller.html",
    "customer/index.html", "manager/index.html",
    "seller/index.html", "warehouseman/index.html",
]
# runtime refs resolved relative to the entry's own directory
runtime_refs = {
    "shop.html": ["icons/molido.svg", "shop-update.json"],
    "customer/index.html": ["icons/molido.svg", "shop-update.json"],
    "mobile.html": ["mobile-update.json"],
    "warehouseman/index.html": ["mobile-update.json"],
    "owner.html": ["owner-update.json"],
    "manager/index.html": ["owner-update.json"],
    "seller.html": ["seller-update.json"],
    "seller/index.html": ["seller-update.json"],
}
bad = []
for rel in entries:
    f = docs / rel
    if not f.exists():
        bad.append(f"{rel}: entry file missing")
        continue
    for ref in re.findall(r'(?:src|href)="([^"]+)"', f.read_text(encoding="utf-8")):
        if ref.startswith(("http://", "https://", "data:", "blob:", "#", "mailto:")):
            continue
        path = unquote(urlparse(ref).path)
        if path.startswith("/"):
            bad.append(f"{rel}: absolute path {ref}")
            continue
        target = (f.parent / path).resolve()
        if path.endswith("/"):
            target = target / "index.html"
        if not target.exists():
            bad.append(f"{rel}: missing {ref}")
    for ref in runtime_refs.get(rel, []):
        if not (f.parent / ref).exists():
            bad.append(f"{rel}: missing runtime ref {ref}")
if bad:
    print("PWA asset check FAILED:")
    print("\n".join(bad))
    sys.exit(1)
print("PWA asset check OK")
