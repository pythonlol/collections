#!/usr/bin/env python3
"""Extract video IDs from markdown files and save to videos.json."""

import re
import json
from pathlib import Path

VAULT = Path(__file__).parent
videos = []

for sub in sorted(VAULT.iterdir()):
    if not sub.is_dir() or sub.name in ('images', '.obsidian', '.git'):
        continue
    for md in sorted(sub.glob('*.md')):
        if md.name.startswith('00_'):
            continue
        content = md.read_text(encoding='utf-8')
        m = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
        if not m:
            continue
        fm = {}
        for line in m.group(1).split('\n'):
            if ':' in line:
                key, _, value = line.partition(':')
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                    value = value[1:-1]
                fm[key.strip()] = value
        url = fm.get('url', '')
        vid_m = re.search(r'/video/(\d+)', url)
        if vid_m:
            videos.append({
                "id": vid_m.group(1),
                "category": sub.name,
                "title": fm.get('title', '')[:60]
            })

out = VAULT / 'videos.json'
out.write_text(json.dumps(videos, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"Saved {len(videos)} videos to {out}")
