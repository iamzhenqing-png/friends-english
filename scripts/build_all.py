#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_all.py — 一键构建完整数据

执行顺序:
  1. fetch_emory.py   下载 10 季原始 JSON
  2. build_dialogues  生成 scripts/out/dialogues.js
  3. build_words      生成 scripts/out/words.js
  4. build_dict       生成 scripts/out/dict.js
  5. 备份旧数据 + 拷贝到 data/

用法:
    python3 build_all.py                    # 全流程 (默认 600 对话, 3000 词)
    python3 build_all.py --dialogues 1000 --words 5000
    python3 build_all.py --dry-run          # 只生成到 scripts/out/, 不覆盖 data/
    python3 build_all.py --no-fetch         # 跳过下载 (raw 已齐时)
"""
from __future__ import annotations
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
DATA_DIR = PROJECT_ROOT / "data"
OUT_DIR = ROOT / "out"
BACKUP_DIR = PROJECT_ROOT / "data.backup"


def run(cmd: list[str]) -> None:
    print(f"\n$ {' '.join(cmd)}")
    r = subprocess.run(cmd, cwd=str(ROOT))
    if r.returncode != 0:
        print(f"FAILED: {' '.join(cmd)}", file=sys.stderr)
        sys.exit(r.returncode)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dialogues", type=int, default=600, help="对话段数上限")
    ap.add_argument("--words", type=int, default=3000, help="高频词上限")
    ap.add_argument("--dry-run", action="store_true", help="只生成到 scripts/out/, 不覆盖 data/")
    ap.add_argument("--no-fetch", action="store_true", help="跳过下载阶段")
    ap.add_argument("--force-fetch", action="store_true", help="强制重新下载")
    args = ap.parse_args()

    t0 = time.time()
    PY = sys.executable

    print("#" * 60)
    print(f"# Friends English Data Pipeline")
    print(f"# dialogues<={args.dialogues}  words<={args.words}  dry-run={args.dry_run}")
    print("#" * 60)

    # 1. fetch
    if not args.no_fetch:
        cmd = [PY, "fetch_emory.py"]
        if args.force_fetch:
            cmd.append("--force")
        run(cmd)

    # 2. dialogues
    run([PY, "build_dialogues.py", "--limit", str(args.dialogues)])

    # 3. words
    run([PY, "build_words.py", "--limit", str(args.words)])

    # 4. dict
    run([PY, "build_dict.py"])

    # 5. deploy to data/
    if args.dry_run:
        print("\n[dry-run] 生成的文件位于:")
        for name in ("dialogues.js", "words.js", "dict.js"):
            p = OUT_DIR / name
            if p.exists():
                print(f"  {p}  ({p.stat().st_size/1024:.1f} KB)")
        print("未覆盖 data/. 确认无误后, 去掉 --dry-run 重新运行即可")
    else:
        BACKUP_DIR.mkdir(exist_ok=True)
        ts = time.strftime("%Y%m%d-%H%M%S")
        for name in ("words.js", "dialogues.js", "dict.js"):
            src = OUT_DIR / name
            dst = DATA_DIR / name
            if not src.exists():
                print(f"[WARN] 缺少 {src.name}, 跳过")
                continue
            if dst.exists():
                backup = BACKUP_DIR / f"{name}.{ts}.bak"
                shutil.copy2(dst, backup)
                print(f"  [backup] {name} -> data.backup/{backup.name}")
            shutil.copy2(src, dst)
            print(f"  [deploy] {name} -> data/{name}  ({src.stat().st_size/1024:.1f} KB)")

    dt = time.time() - t0
    print(f"\nDone in {dt:.1f}s")


if __name__ == "__main__":
    main()
