#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_emory.py — 下载 Emory NLP Character Mining 的 Friends 10 季 JSON 源数据。

数据源: https://github.com/emorynlp/character-mining  (Apache 2.0)
每季一个 JSON, 结构:
  season_id -> episodes[].episode_id -> scenes[].utterances[]
  utterance 关键字段: speakers(list), transcript(str), tokens(list[list[str]])

用法:
    python3 fetch_emory.py            # 下载全部 10 季 (已缓存则跳过)
    python3 fetch_emory.py --force    # 强制重新下载

下载完成后的文件位于 scripts/raw/friends_season_{01..10}.json
"""
from __future__ import annotations
import argparse
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

BASE_URL = "https://raw.githubusercontent.com/emorynlp/character-mining/master/json"
SEASONS = list(range(1, 11))

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw"
RAW_DIR.mkdir(exist_ok=True, parents=True)


def download(season: int, force: bool = False) -> Path:
    fname = f"friends_season_{season:02d}.json"
    out = RAW_DIR / fname
    if out.exists() and not force:
        size_kb = out.stat().st_size / 1024
        print(f"  [skip] S{season:02d} 已缓存 ({size_kb:.0f} KB)")
        return out

    url = f"{BASE_URL}/{fname}"
    print(f"  [get ] S{season:02d} <- {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "friends-english-builder/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
    except urllib.error.URLError as e:
        print(f"  [ERR ] S{season:02d} 下载失败: {e}", file=sys.stderr)
        raise
    out.write_bytes(data)
    print(f"  [ok  ] S{season:02d} -> {out.name}  ({len(data)/1024:.0f} KB)")
    return out


def main():
    ap = argparse.ArgumentParser(description="Download Friends JSON data (Emory NLP)")
    ap.add_argument("--force", action="store_true", help="force re-download")
    args = ap.parse_args()

    print("=" * 60)
    print("Fetching Friends scripts from Emory NLP character-mining")
    print("=" * 60)

    for s in SEASONS:
        download(s, force=args.force)

    total = sum(p.stat().st_size for p in RAW_DIR.glob("friends_season_*.json"))
    print("-" * 60)
    print(f"Done. 10 seasons, total {total/1024/1024:.2f} MB -> {RAW_DIR}")


if __name__ == "__main__":
    main()
