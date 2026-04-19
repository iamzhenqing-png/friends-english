#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_dialogues.py — 把 Emory JSON 转成 data/dialogues.js

输出格式 (严格对齐 js/app.js 渲染器):
    window.DIALOGUES_DATA = [
      {
        id, s, e, title, tags, level, situation, character, style, summary, lines: [{c, en, zh}]
      }, ...
    ]

评分规则 (越高越优先入选):
    + 六人组主演台词占比
    + 出现经典桥段关键词 (pivot / break / how you doin' / smelly cat ...)
    + 行数在 4-8 之间最优
    + 有至少一次情绪爆发 (感叹号/全大写)
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_common import (  # noqa
    MAIN_CAST, norm_speaker, infer_situation, infer_style, infer_tags,
    guess_sentence_level, js_dump_array,
)

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw"
OUT_DIR = ROOT / "out"
OUT_DIR.mkdir(exist_ok=True, parents=True)

# ==== 经典桥段关键词加分 ==========================================
ICONIC_BONUS_KWS = [
    "pivot", "we were on a break", "how you doin", "smelly cat",
    "unagi", "oh. my. god", "could i be any more",
    "she's your lobster", "my sandwich", "joey doesn't share food",
]

# ==== 集标题 (Emory 没给集名, 自己内置 10x24 映射) ==================
# 这是一份精简的集标题表, 覆盖 S1-S10; 如果没命中就用 "The One ..." 占位
EPISODE_TITLES: dict[str, str] = {
    "s01_e01": "The One Where Monica Gets a Roommate",
    "s01_e02": "The One with the Sonogram at the End",
    "s01_e07": "The One with the Blackout",
    "s02_e07": "The One Where Ross Finds Out",
    "s02_e14": "The One with the Prom Video",
    "s03_e15": "The One Where Ross and Rachel Take a Break",
    "s03_e16": "The One with the Morning After",
    "s04_e12": "The One with the Embryos",
    "s04_e24": "The One with Ross's Wedding",
    "s05_e08": "The One with All the Thanksgivings",
    "s05_e14": "The One Where Everybody Finds Out",
    "s06_e25": "The One with the Proposal",
    "s07_e24": "The One with Monica and Chandler's Wedding",
    "s08_e04": "The One with the Videotape",
    "s09_e23": "The One in Barbados",
    "s10_e17": "The Last One",
}


def episode_title(ep_id: str) -> str:
    """'s01_e01' -> title"""
    if ep_id in EPISODE_TITLES:
        return EPISODE_TITLES[ep_id]
    # 兜底: "The One from S01E05"
    m = re.match(r"s(\d{2})_e(\d{2})", ep_id)
    if m:
        return f"The One from S{int(m.group(1)):02d}E{int(m.group(2)):02d}"
    return ep_id


# ==== 句子 -> 中文 (极简版, 只翻短语/常见句; 大多数留空) =============
# 为了 "真实数据优先, 不造假翻译", 翻译留空时前端不渲染 zh 行
QUICK_ZH = {
    "yeah": "是啊", "yes": "是", "no": "不", "okay": "好的", "ok": "好的",
    "oh my god": "我的天啊", "oh god": "天啊", "jesus": "天啊",
    "come on": "拜托", "come on!": "拜托！", "shut up": "闭嘴", "shut up!": "别吵！",
    "no way": "不可能", "no way!": "不可能！", "really?": "真的？", "seriously?": "认真的？",
    "i know": "我知道", "i know!": "我知道！", "i don't know": "我不知道",
    "thank you": "谢谢", "thanks": "谢了", "sorry": "对不起", "i'm sorry": "对不起",
    "hi": "嗨", "hello": "你好", "hey": "嘿", "bye": "再见", "see you": "再见",
    "how are you?": "你怎么样？", "how you doin'?": "你好吗？", "how you doin?": "你好吗？",
    "what?": "什么？", "what?!": "什么？！", "why?": "为什么？", "why not?": "为什么不？",
    "all right": "好吧", "alright": "好吧", "of course": "当然",
    "i love you": "我爱你", "i love you.": "我爱你。", "i miss you": "我想你",
    "let's go": "我们走吧", "go away": "走开", "get out": "出去",
    "please": "请", "sure": "当然", "maybe": "也许", "never": "从不",
    "wow": "哇", "whoa": "哇", "oh": "哦", "ah": "啊",
}


def quick_translate(en: str) -> str:
    """尝试给一句英文配个简单中文, 没有匹配就返回空"""
    key = en.strip().lower().rstrip(".!?").strip()
    if key in QUICK_ZH:
        return QUICK_ZH[key]
    # 短句且全是 quick dict 里的词
    key2 = en.strip().lower()
    if key2 in QUICK_ZH:
        return QUICK_ZH[key2]
    return ""


# ==== 核心转换 =====================================================

def utt_text(u: dict) -> str:
    """优先用 transcript_with_note (保留动作), 其次 transcript"""
    txt = u.get("transcript") or ""
    return txt.strip()


def convert_scene(season_id: str, episode_id: str, scene: dict) -> dict | None:
    """scene -> dialogue dict; 不合格返回 None"""
    utts = scene.get("utterances") or []
    if not utts:
        return None

    lines: list[dict] = []
    main_cnt = 0
    total_cnt = 0

    for u in utts:
        speakers = u.get("speakers") or []
        text = utt_text(u)
        if not text or len(text) < 2:
            continue
        # 取第一个说话人
        raw_spk = speakers[0] if speakers else ""
        short = norm_speaker(raw_spk)
        total_cnt += 1
        if short is None:
            continue  # 非主演, 跳过
        main_cnt += 1

        lines.append({
            "c": short,
            "en": text,
            "zh": quick_translate(text),
        })

    if total_cnt == 0 or main_cnt / total_cnt < 0.6:
        return None  # 非主演戏份太多
    if not (3 <= len(lines) <= 10):
        return None  # 长度不合格

    all_en = " ".join(l["en"] for l in lines)
    chars_in_scene = sorted({l["c"] for l in lines})

    # 情境 / 风格 / 标签
    situation = infer_situation(all_en)
    style = infer_style(all_en)
    tags = infer_tags(all_en)
    # iconic / 经典加标签
    if any(kw in all_en.lower() for kw in ICONIC_BONUS_KWS) and "iconic" not in style:
        style.insert(0, "iconic")
        tags = list(dict.fromkeys(["classic"] + tags))[:3]

    # 难度: 看最长一句
    hardest = max(guess_sentence_level(l["en"]) for l in lines)

    # 打分
    score = 0.0
    score += min(main_cnt / max(total_cnt, 1), 1.0) * 10           # 主演占比
    score += 5 if 4 <= len(lines) <= 8 else 2                       # 长度甜区
    if any(kw in all_en.lower() for kw in ICONIC_BONUS_KWS):
        score += 8
    if "emotional" in style:
        score += 2
    if "iconic" in style:
        score += 4
    if len(chars_in_scene) >= 3:
        score += 2  # 多人互动更有戏
    # 含问号/感叹号加点分
    score += min(all_en.count("?") + all_en.count("!"), 5) * 0.4

    # scene_id 形如 s01_e01_c02 -> 序号
    scene_num = 0
    m = re.search(r"_c(\d+)$", scene.get("scene_id", ""))
    if m:
        scene_num = int(m.group(1))

    season_n = int(re.sub(r"\D", "", season_id) or "0")
    ep_m = re.search(r"e(\d+)", episode_id)
    ep_n = int(ep_m.group(1)) if ep_m else 0

    return {
        "id": f"s{season_n:02d}e{ep_n:02d}-{scene_num:02d}",
        "s": f"S{season_n:02d}",
        "e": f"E{ep_n:02d}",
        "title": episode_title(episode_id),
        "tags": tags,
        "level": hardest,
        "situation": situation,
        "character": chars_in_scene,
        "style": style,
        "summary": "",  # 留空, 前端可不显示; 自动生成摘要准确度太低, 宁缺勿滥
        "lines": lines,
        "_score": round(score, 2),
    }


def build(limit: int | None = None) -> list[dict]:
    out: list[dict] = []
    for season in range(1, 11):
        path = RAW_DIR / f"friends_season_{season:02d}.json"
        if not path.exists():
            print(f"  [miss] {path.name} 不存在, 跳过")
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        season_id = data.get("season_id", f"s{season:02d}")
        ep_cnt = 0
        scene_cnt = 0
        kept = 0
        for ep in data.get("episodes", []):
            ep_cnt += 1
            ep_id = ep.get("episode_id", "")
            for scene in ep.get("scenes", []):
                scene_cnt += 1
                d = convert_scene(season_id, ep_id, scene)
                if d:
                    out.append(d)
                    kept += 1
        print(f"  S{season:02d}: {ep_cnt} 集 / {scene_cnt} 场景 / 入选 {kept}")

    # 按分数排序, 裁到 limit
    out.sort(key=lambda x: x["_score"], reverse=True)
    if limit and len(out) > limit:
        out = out[:limit]

    # 按季集重新排序, 给用户看更自然
    out.sort(key=lambda x: (x["s"], x["e"], x["id"]))
    # 去掉内部字段
    for d in out:
        d.pop("_score", None)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=600, help="最多保留多少段对话 (按质量打分排序)")
    ap.add_argument("--out", default=str(OUT_DIR / "dialogues.js"))
    args = ap.parse_args()

    print("=" * 60)
    print(f"Building dialogues  (limit={args.limit})")
    print("=" * 60)

    data = build(limit=args.limit)
    header = (
        "// 老友记经典对话 / 台词数据 (从 Emory NLP character-mining 自动构建)\n"
        "// 字段: id | s/e 季集 | title | tags | level | situation | character | style | summary | lines[{c,en,zh}]\n"
        f"// 共 {len(data)} 段, 来自 10 季真实剧本"
    )
    out_path = Path(args.out)
    out_path.write_text(js_dump_array(data, "DIALOGUES_DATA", header), encoding="utf-8")
    print(f"Done. {len(data)} dialogues -> {out_path}")
    # 统计
    from collections import Counter
    c_situ = Counter(s for d in data for s in d["situation"])
    c_style = Counter(s for d in data for s in d["style"])
    c_char = Counter(c for d in data for c in d["character"])
    print("  situation:", c_situ.most_common(8))
    print("  style:    ", c_style.most_common(8))
    print("  character:", c_char.most_common(6))


if __name__ == "__main__":
    main()
