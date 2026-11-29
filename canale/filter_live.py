#!/usr/bin/env python3
"""Build the LIVE-ONLY editions from canale-ro.m3u.

Reads the merged list (produced by merge.py), tests every stream URL,
and writes canale-ro-live.m3u / .m3u8 / .json containing only the
channels whose stream answered. Fail-safe: if the check looks broken
(too few alive), the live editions are written as a copy of the full
list, so they always exist and never come out empty.
merge.py and the full-list outputs are never touched by this script.
"""
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "canale"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
TIMEOUT = 10
WORKERS = 24


def parse(text):
    lines = [l.rstrip("\n") for l in text.splitlines()]
    entries = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("#EXTINF"):
            meta = lines[i]
            name = meta.rsplit(",", 1)[-1] if "," in meta else "Canal"
            m = re.search(r'group-title="([^"]*)"', meta)
            group = m.group(1) if m else ""
            url = lines[i + 1] if i + 1 < len(lines) else ""
            entries.append((meta, name, group, url))
            i += 2
        else:
            i += 1
    return entries


def alive(url):
    if not url.startswith("http"):
        return False
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            r.read(1)
            return 200 <= r.status < 400
    except Exception:
        return False


def main():
    with open(f"{BASE}/canale-ro.m3u", encoding="utf-8") as f:
        text = f.read()
    entries = parse(text)
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        flags = list(ex.map(lambda e: alive(e[3]), entries))
    live = [e for e, ok in zip(entries, flags) if ok]
    print(f"checked {len(entries)} channels, {len(live)} alive")
    if len(live) < max(20, len(entries) // 4):
        print("WARNING: check looks broken, live edition = full list copy")
        live = entries
    m3u = "#EXTM3U\n" + "".join(f"{e[0]}\n{e[3]}\n" for e in live)
    for ext in ("m3u", "m3u8"):
        with open(f"{BASE}/canale-ro-live.{ext}", "w", encoding="utf-8") as f:
            f.write(m3u)
    data = [{"name": e[1], "group": e[2], "url": e[3]} for e in live]
    with open(f"{BASE}/canale-ro-live.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"wrote live editions with {len(live)} channels")


if __name__ == "__main__":
    main()
