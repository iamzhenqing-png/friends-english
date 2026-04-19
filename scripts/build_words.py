#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_words.py — 从 10 季全剧本统计高频词并生成 data/words.js

流程:
  1. 遍历 10 季 JSON, 抽出所有 utterance.transcript
  2. 分词 + 小写化 + 去停用词 + 去噪声 (数字/超长词/标点)
  3. 统计词频 (同时记录首次出现的 S/E/角色 作为真实例句)
  4. 取 top N (默认 3000) 生成 words.js, 字段完全对齐前端
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_common import (
    norm_speaker, infer_situation, infer_style, guess_word_level,
    js_dump_array, MAIN_CAST,
)
from lib_dict import phonetic, meaning, guess_pos

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw"
OUT_DIR = ROOT / "out"
OUT_DIR.mkdir(exist_ok=True, parents=True)

# 停用词 (功能词, 不进高频表)
STOPWORDS = {
    "the","a","an","and","or","but","so","if","because","as","of","in","on","at","to","for",
    "with","by","from","into","onto","over","under","through","after","before",
    "is","am","are","was","were","be","been","being","have","has","had","having",
    "do","does","did","doing","will","would","can","could","should","may","might","must","shall",
    "ll","ve","re","s","d","m","t",  # 缩略残渣
    "i","you","he","she","we","they","it","me","him","her","us","them",
    "my","your","his","its","our","their","this","that","these","those",
    "not","no","yes","oh","ah","uh","um","hmm","er","well","ok","okay",
    "very","just","only","really","too","also","even",
    "there","here","where","when","what","who","which","how","why","whose",
    "about","up","down","out","off","away","back","then","than","such",
    "get","got","gets","getting","go","going","went","gone","come","came","coming",
    "one","two","three","some","any","all","every","each","other","another","same",
    "now","still","already","always","never","ever","yet","soon","today","tomorrow","yesterday",
    "good","bad","nice",   # 太常见, 频次虚高, 挪到 seed
    "say","said","saying","tell","told","telling","know","knew","known","think","thought",
    "want","wanted","wanting","need","needed","see","saw","seen","look","looking",
    "ross","rachel","monica","chandler","joey","phoebe",  # 人名
    # 缩略 (I'm / it's / don't 本质是两词融合, 不单独计入高频)
    "i'm","it's","don't","that's","he's","she's","we're","they're","you're","we've","i've",
    "you've","they've","he'd","she'd","we'd","i'd","you'd","they'd","won't","wouldn't","can't",
    "couldn't","shouldn't","didn't","doesn't","isn't","aren't","wasn't","weren't","hasn't","haven't",
    "hadn't","let's","there's","here's","what's","who's","where's","how's","when's","ya",
    "y'know","gonna","wanna","gotta","lemme","gimme","ain't","kinda","sorta","dunno",
}

# 噪声: 舞台指示 / 非词字符
NOISE_RE = re.compile(r"^[0-9]+$|^[a-z]$|^'s$|^n't$")


def extract_words(text: str) -> list[str]:
    # 抽出 [a-z']+, 去掉首尾撇号; 'll / 've / 're 等另行处理
    out: list[str] = []
    for m in re.finditer(r"[A-Za-z][A-Za-z']*", text):
        w = m.group(0).lower().strip("'")
        if not w:
            continue
        if NOISE_RE.match(w):
            continue
        if w in STOPWORDS:
            continue
        if len(w) < 2:
            continue
        if len(w) > 15:
            continue  # 超长词一般是拼接错误
        out.append(w)
    return out


def build(limit: int = 3000) -> list[dict]:
    counter: Counter[str] = Counter()
    # 首次出现的例句
    first_sample: dict[str, tuple[str, str, str, str]] = {}  # word -> (s, e, char, en)
    # 每个词最常出现的说话人
    word_speakers: dict[str, Counter] = defaultdict(Counter)

    for season in range(1, 11):
        path = RAW_DIR / f"friends_season_{season:02d}.json"
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for ep in data.get("episodes", []):
            ep_id = ep.get("episode_id", "")
            ep_m = re.search(r"e(\d+)", ep_id)
            ep_n = int(ep_m.group(1)) if ep_m else 0
            s_tag = f"S{season:02d}"
            e_tag = f"E{ep_n:02d}"
            for sc in ep.get("scenes", []):
                for u in sc.get("utterances", []):
                    text = (u.get("transcript") or "").strip()
                    if not text:
                        continue
                    speakers = u.get("speakers") or []
                    spk = norm_speaker(speakers[0]) if speakers else None

                    for w in extract_words(text):
                        counter[w] += 1
                        if spk and spk in MAIN_CAST:
                            word_speakers[w][spk] += 1
                        if w not in first_sample and len(text) <= 120:
                            first_sample[w] = (s_tag, e_tag, spk or "?", text)

    print(f"  词汇总表: {len(counter)} 个不重复单词, 总 token {sum(counter.values())}")

    top = counter.most_common(limit)
    print(f"  取 top {len(top)} 做输出")

    out: list[dict] = []
    for rank, (w, freq) in enumerate(top, 1):
        # 找出说话人画像: 若某角色占比 > 40% 则写进 character, 否则写 "all"
        spk_counter = word_speakers.get(w, Counter())
        total_spk = sum(spk_counter.values())
        characters: list[str] = []
        if total_spk > 0:
            top_spk = spk_counter.most_common(3)
            for name, cnt in top_spk:
                if cnt / total_spk >= 0.35:
                    characters.append(name)
        if not characters:
            characters = ["all"]

        sample = first_sample.get(w)
        ex_en = sample[3] if sample else ""
        ex_c = sample[2] if sample else "all"
        ex_s = sample[0] if sample else "S01"
        ex_e = sample[1] if sample else "E01"

        # situation / style 从例句推断
        situation = infer_situation(ex_en or w)
        style = infer_style(ex_en or w)

        # 释义
        pron = phonetic(w)
        m = meaning(w)
        # pos: 没查到释义时猜一下, 有释义时也给个默认
        pos = guess_pos(w)

        # tag: 老友记标志词
        tags = ["daily"]
        if w in {"pivot", "unagi", "lobster", "smelly"}:
            tags = ["classic", "iconic"]

        # 过滤: 如果既没释义、也非常罕见 (freq < 5), 丢掉
        if not m and freq < 5:
            continue

        out.append({
            "word": w,
            "phonetic": pron,
            "pos": pos,
            "meaning": m,  # 可能为空串, 前端容忍
            "freq": freq,
            "level": guess_word_level(w),
            "situation": situation,
            "character": characters,
            "style": style,
            "tags": tags,
            "examples": [{
                "en": ex_en,
                "zh": "",  # 句子级中文留空, 前端 words.js 原本 examples.zh 只影响词卡下方小字, 空即不显示
                "s": ex_s,
                "e": ex_e,
                "c": ex_c,
            }] if ex_en else [],
        })

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=3000)
    ap.add_argument("--out", default=str(OUT_DIR / "words.js"))
    args = ap.parse_args()

    print("=" * 60)
    print(f"Building words  (top {args.limit})")
    print("=" * 60)

    data = build(limit=args.limit)
    header = (
        "// 老友记高频词汇数据 (从 Emory NLP character-mining 自动构建)\n"
        "// 字段: word | phonetic | pos | meaning | freq | level | situation | character | style | tags | examples\n"
        f"// 共 {len(data)} 个高频词, 频次基于 10 季真实剧本统计"
    )
    Path(args.out).write_text(js_dump_array(data, "WORDS_DATA", header), encoding="utf-8")
    print(f"Done. {len(data)} words -> {args.out}")

    # 统计
    with_meaning = sum(1 for w in data if w["meaning"])
    with_phonetic = sum(1 for w in data if w["phonetic"])
    print(f"  有中文释义: {with_meaning} / {len(data)}  ({with_meaning*100//max(len(data),1)}%)")
    print(f"  有音标:     {with_phonetic} / {len(data)}  ({with_phonetic*100//max(len(data),1)}%)")


if __name__ == "__main__":
    main()
