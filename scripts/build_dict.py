#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_dict.py — 生成 data/dict.js

这份文件与 words.js 互为补充:
  - words.js: 包含 ~3000 高频词的完整卡片 (音标/词性/中文/例句/情境/风格)
  - dict.js : 含更大范围但更简单的英汉对照 (只给 pos+meaning), 覆盖剩余词
           + 提供 window.normalizeWord / window.lookupWord 函数 (前端 tooltip 用)

逻辑:
  从 words.js 构建 + 补充内置 COMMON_DICT (pronoun/aux/常见虚词), 最后附加 JS 查询函数。
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_dict import SEED_CN, meaning, guess_pos

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "out"
OUT_DIR.mkdir(exist_ok=True, parents=True)

# 必带的常用虚词词典 (与原 data/dict.js 对齐)
BASE_DICT: dict[str, dict] = {
    "i":  {"pos": "pron.", "meaning": "我"},
    "you": {"pos": "pron.", "meaning": "你；你们"},
    "he": {"pos": "pron.", "meaning": "他"},
    "she": {"pos": "pron.", "meaning": "她"},
    "we": {"pos": "pron.", "meaning": "我们"},
    "they": {"pos": "pron.", "meaning": "他们"},
    "me": {"pos": "pron.", "meaning": "我（宾格）"},
    "him": {"pos": "pron.", "meaning": "他（宾格）"},
    "her": {"pos": "pron.", "meaning": "她（宾格/所有格）"},
    "them": {"pos": "pron.", "meaning": "他们（宾格）"},
    "my": {"pos": "pron.", "meaning": "我的"},
    "your": {"pos": "pron.", "meaning": "你的"},
    "his": {"pos": "pron.", "meaning": "他的"},
    "our": {"pos": "pron.", "meaning": "我们的"},
    "their": {"pos": "pron.", "meaning": "他们的"},
    "this": {"pos": "pron.", "meaning": "这；这个"},
    "that": {"pos": "pron./conj.", "meaning": "那；那个"},
    "these": {"pos": "pron.", "meaning": "这些"},
    "those": {"pos": "pron.", "meaning": "那些"},
    "is": {"pos": "v.", "meaning": "是（单三）"},
    "are": {"pos": "v.", "meaning": "是（复数/第二人称）"},
    "was": {"pos": "v.", "meaning": "是（过去时）"},
    "were": {"pos": "v.", "meaning": "是（过去时复数）"},
    "am": {"pos": "v.", "meaning": "是（第一人称）"},
    "be": {"pos": "v.", "meaning": "是；成为"},
    "been": {"pos": "v.", "meaning": "be 的过去分词"},
    "being": {"pos": "v.", "meaning": "be 的现在分词"},
    "have": {"pos": "v.", "meaning": "有；拥有"},
    "has": {"pos": "v.", "meaning": "有（单三）"},
    "had": {"pos": "v.", "meaning": "有（过去时）"},
    "do": {"pos": "v.", "meaning": "做"},
    "does": {"pos": "v.", "meaning": "做（单三）"},
    "did": {"pos": "v.", "meaning": "做（过去时）"},
    "will": {"pos": "aux.", "meaning": "将要"},
    "would": {"pos": "aux.", "meaning": "将要；愿意"},
    "can": {"pos": "aux.", "meaning": "能；可以"},
    "could": {"pos": "aux.", "meaning": "能（过去）；可能"},
    "should": {"pos": "aux.", "meaning": "应该"},
    "may": {"pos": "aux.", "meaning": "可以；也许"},
    "might": {"pos": "aux.", "meaning": "可能"},
    "must": {"pos": "aux.", "meaning": "必须"},
    "a": {"pos": "art.", "meaning": "一个"},
    "an": {"pos": "art.", "meaning": "一个（元音前）"},
    "the": {"pos": "art.", "meaning": "这；那（定冠词）"},
    "and": {"pos": "conj.", "meaning": "和；而且"},
    "or": {"pos": "conj.", "meaning": "或；或者"},
    "but": {"pos": "conj.", "meaning": "但是"},
    "so": {"pos": "conj.", "meaning": "所以"},
    "if": {"pos": "conj.", "meaning": "如果"},
    "of": {"pos": "prep.", "meaning": "……的"},
    "in": {"pos": "prep.", "meaning": "在……里"},
    "on": {"pos": "prep.", "meaning": "在……上"},
    "at": {"pos": "prep.", "meaning": "在；于"},
    "to": {"pos": "prep.", "meaning": "到；向"},
    "for": {"pos": "prep.", "meaning": "为；给"},
    "with": {"pos": "prep.", "meaning": "和；跟"},
    "by": {"pos": "prep.", "meaning": "通过；由"},
    "from": {"pos": "prep.", "meaning": "从"},
    "not": {"pos": "adv.", "meaning": "不"},
    "no": {"pos": "adv.", "meaning": "不；没有"},
    "yes": {"pos": "adv.", "meaning": "是的"},
    "very": {"pos": "adv.", "meaning": "非常"},
    "just": {"pos": "adv.", "meaning": "只是；刚刚"},
    "really": {"pos": "adv.", "meaning": "真的；非常"},
    "only": {"pos": "adv.", "meaning": "只；仅"},
    "too": {"pos": "adv.", "meaning": "也；太"},
    "now": {"pos": "adv.", "meaning": "现在"},
    "then": {"pos": "adv.", "meaning": "然后；那时"},
}


def build() -> dict:
    """合并: BASE_DICT + SEED_CN + ECDICT (通过 lib_dict.meaning 查询)"""
    d: dict[str, dict] = {}
    # 1) BASE_DICT 最高优先级
    d.update({k: dict(v) for k, v in BASE_DICT.items()})
    # 2) SEED_CN 补充
    for w, cn in SEED_CN.items():
        if w not in d:
            d[w] = {"pos": guess_pos(w), "meaning": cn}
    # 3) 再通过 meaning() 顺带把一些常见扩展词拉进来 (仅查 seed + ecdict)
    # 这里限定一个 "扩展池", 避免 dict.js 膨胀过大
    EXTRA_POOL = [
        "hello","goodbye","maybe","actually","honestly","definitely","probably",
        "awesome","terrible","horrible","amazing","fantastic","perfect",
        "morning","afternoon","evening","midnight",
        "restaurant","bedroom","garden","street","city","country","building",
        "computer","laptop","internet","email","phone","camera","video",
        "doctor","nurse","teacher","student","lawyer","police","waiter",
    ]
    for w in EXTRA_POOL:
        if w in d:
            continue
        m = meaning(w)
        if m:
            d[w] = {"pos": guess_pos(w), "meaning": m}
    return d


# 附加的 JS 尾部: normalizeWord + lookupWord (从原 dict.js 搬过来)
JS_TAIL = r"""
/* -------------- 单词规范化 + 查询 -------------- */
window.normalizeWord = function (w) {
  if (!w) return "";
  return String(w).toLowerCase().trim().replace(/^['"]+|['"]+$/g, "");
};

window.lookupWord = function (word) {
  const w = window.normalizeWord(word);
  if (!w) return null;
  // 1) 先在高频词库里查 (包含完整释义、音标)
  const from = window.WORDS_DATA && window.WORDS_DATA.find(x => window.normalizeWord(x.word) === w);
  if (from) {
    return { word: from.word, phonetic: from.phonetic, pos: from.pos, meaning: from.meaning, source: "words" };
  }
  // 2) 再查常用词典
  if (window.COMMON_DICT[w]) {
    return { word: w, phonetic: "", pos: window.COMMON_DICT[w].pos, meaning: window.COMMON_DICT[w].meaning, source: "common" };
  }
  // 3) 试一下去掉末尾 s/es/ed/ing
  const stems = [
    w.replace(/ies$/, "y"), w.replace(/es$/, ""), w.replace(/s$/, ""),
    w.replace(/ed$/, ""), w.replace(/d$/, ""), w.replace(/ing$/, ""), w.replace(/ing$/, "e")
  ];
  for (const s of stems) {
    if (!s || s === w) continue;
    if (window.COMMON_DICT[s]) return { word: s, phonetic: "", pos: window.COMMON_DICT[s].pos, meaning: window.COMMON_DICT[s].meaning, source: "common-stem" };
    const hit = window.WORDS_DATA && window.WORDS_DATA.find(x => window.normalizeWord(x.word) === s);
    if (hit) return { word: hit.word, phonetic: hit.phonetic, pos: hit.pos, meaning: hit.meaning, source: "words-stem" };
  }
  return null;
};
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_DIR / "dict.js"))
    args = ap.parse_args()

    print("=" * 60)
    print("Building dict.js")
    print("=" * 60)

    d = build()
    print(f"  词条数: {len(d)}")

    header = (
        "// 简易英汉词典: 用于对话中任意单词 hover 时查释义\n"
        "// 只收录最高频的常见词, 更完整释义由 words.js 提供\n"
        f"// 共 {len(d)} 条"
    )
    body = f"{header}\nwindow.COMMON_DICT = {json.dumps(d, ensure_ascii=False, separators=(',', ':'))};\n"
    body += JS_TAIL
    Path(args.out).write_text(body, encoding="utf-8")
    print(f"Done. -> {args.out}")


if __name__ == "__main__":
    main()
