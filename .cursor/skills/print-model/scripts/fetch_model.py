#!/usr/bin/env python3
"""Download a model file (STL/3MF/ZIP) into a local folder.

Usage:
  python3 fetch_model.py <url> <dest_dir> [filename]

Writes source.txt with the URL. Exits non-zero on HTML login walls.
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

UA = "Mozilla/5.0 (compatible; NozzleLinkPrintSkill/1.0)"


def main() -> int:
    if len(sys.argv) < 3:
        print("Usage: fetch_model.py <url> <dest_dir> [filename]", file=sys.stderr)
        return 2

    url = sys.argv[1]
    dest = Path(sys.argv[2])
    dest.mkdir(parents=True, exist_ok=True)

    name = sys.argv[3] if len(sys.argv) > 3 else Path(unquote(urlparse(url).path)).name
    if not name or name in {"", "/"}:
        name = "model.bin"

    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=60) as resp:
        data = resp.read()
        ctype = (resp.headers.get("Content-Type") or "").lower()

    if b"<html" in data[:200].lower() or "text/html" in ctype:
        print("Download looks like an HTML page (login/paywall?).", file=sys.stderr)
        (dest / "source.txt").write_text(f"FAILED_HTML\n{url}\n", encoding="utf-8")
        return 1

    out = dest / name
    out.write_bytes(data)
    (dest / "source.txt").write_text(f"{url}\nsaved: {out.name}\nbytes: {len(data)}\n", encoding="utf-8")
    print(f"Saved {out} ({len(data)} bytes)")

    if out.suffix.lower() == ".zip":
        with zipfile.ZipFile(out) as zf:
            zf.extractall(dest / "unzipped")
        print(f"Extracted to {dest / 'unzipped'}")
        for p in (dest / "unzipped").rglob("*"):
            if p.suffix.lower() in {".stl", ".3mf"}:
                print(f"found {p}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
