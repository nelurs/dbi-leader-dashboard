#!/usr/bin/env python3
"""Rebuilds canale-ro.m3u: base.m3u (curated) + new streams from iptv-org & Free-TV, deduped by URL.
Runs daily via GitHub Actions (.github/workflows/update-canale.yml). Stdlib only."""
import json, re, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = [
    "https://iptv-org.github.io/iptv/countries/ro.m3u",
    "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_romania.m3u8",
]

def key(u): return u.split("?")[0].rstrip("/").lower()

def parse(text):
    out, name, group = [], "", "Altele"
    for ln in text.splitlines():
        t = ln.strip()
        if t.startswith("#EXTINF"):
            i = t.rfind(",")
            name = t[i + 1:].strip() if i >= 0 else ""
            m = re.search(r'group-title="([^"]*)"', t)
            group = m.group(1) if m else "Altele"
        elif t and not t.startswith("#"):
            if name: out.append((name, group, t))
            name = ""
    return out

def clean(n):
    n = re.sub(r"\s*\((?:\d{3,4}p|SD|HD|FHD|UHD)\)\s*", "", n, flags=re.I)
    return n.strip() or n

def main():
    base = parse((HERE / "base.m3u").read_text(encoding="utf-8"))
    have = set()
    out = ["#EXTM3U"]
    for name, group, url in base:
        have.add(key(url))
        out.append(f'#EXTINF:-1 group-title="{group}",{name}')
        out.append(url)
    added = 0
    for src in SOURCES:
        try:
            txt = urllib.request.urlopen(src, timeout=30).read().decode("utf-8", "ignore")
        except Exception as e:
            print(f"WARN: cannot fetch {src}: {e}", file=sys.stderr)
            continue
        for name, _g, url in parse(txt):
            k = key(url)
            if k not in have:
                have.add(k); added += 1
                out.append(f'#EXTINF:-1 group-title="Noi de pe GitHub",{clean(name)}')
                out.append(url)
    text = "\n".join(out) + "\n"
    (HERE / "canale-ro.m3u").write_text(text, encoding="utf-8")
    (HERE / "canale-ro.m3u8").write_text(text, encoding="utf-8")
    entries = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', ln)
            entries.append({"name": ln.rsplit(",", 1)[-1],
                            "group": m.group(1) if m else "Altele",
                            "url": lines[i + 1]})
    (HERE / "canale-ro.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"base={len(base)} added={added} total={len(base) + added}")

if __name__ == "__main__":
    main()
