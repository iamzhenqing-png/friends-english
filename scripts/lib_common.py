#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lib_common.py — 共享常量与文本处理工具

职责:
  1. 规范角色名: "Monica Geller" -> "Monica"; 非六人组一律归为 "Guest" (不写入 character 字段)
  2. 情境推断: 基于关键词 + 说话场景标记猜测 situation
  3. 风格推断: 基于标点、关键词、角色推断 style
  4. 难度判定: 基于词长/句长/词表等级
  5. 主题 tag 推断
"""
from __future__ import annotations
import re
from typing import Iterable

# ==== 六人组 ======================================================
# 前端 js/app.js 里 CHARACTERS 只认这六个, 其它全部归为 "Guest" (不写入 character 字段)
MAIN_CAST = {"Ross", "Rachel", "Monica", "Chandler", "Joey", "Phoebe"}

# Emory 的 speaker 可能是 "Ross Geller" / "Monica Geller" / "Chandler Bing" ...
# 映射到前端短名
FULL_TO_SHORT = {
    "Ross Geller":     "Ross",
    "Rachel Green":    "Rachel",
    "Monica Geller":   "Monica",
    "Chandler Bing":   "Chandler",
    "Joey Tribbiani":  "Joey",
    "Phoebe Buffay":   "Phoebe",
}


def norm_speaker(raw: str) -> str | None:
    """Emory 的 speaker 原始值 -> 前端短名; 不在主演中返回 None"""
    if not raw:
        return None
    if raw in FULL_TO_SHORT:
        return FULL_TO_SHORT[raw]
    # 有时候只有名字
    first = raw.split()[0] if raw else ""
    if first in MAIN_CAST:
        return first
    return None


# ==== 情境推断 =====================================================
# 与 js/app.js 中的 SITUATIONS 严格一致
SITUATION_RULES: list[tuple[str, list[str]]] = [
    ("coffeehouse",    ["central perk", "coffee", "cappuccino", "latte", "gunther"]),
    ("apartment-meal", ["dinner", "lunch", "breakfast", "sandwich", "lasagna", "turkey", "pasta", "pizza"]),
    ("dating",         ["date", "kiss", "hot", "cute", "crush", "flirt", "ask.*out"]),
    ("fight-breakup",  ["break up", "we were on a break", "dump", "cheating", "you're such", "jerk", "hate you"]),
    ("wedding",        ["marry", "wedding", "married", "propose", "proposal", "engaged", "husband", "wife"]),
    ("baby",           ["pregnan", "baby", "birth", "diaper", "labor", "contraction", "emma", "ben"]),
    ("workplace",      ["boss", "office", "fired", "job", "interview", "paycheck", "promotion", "meeting"]),
    ("party",          ["party", "drinks", "drunk", "bar", "club", "champagne"]),
    ("holiday",        ["thanksgiving", "christmas", "new year", "turkey", "halloween", "valentine"]),
    ("travel",         ["london", "vegas", "barbados", "airport", "flight", "hotel", "vacation"]),
    ("embarrassing",   ["naked", "pants", "oh my god", "embarrass", "humiliat"]),
    ("family",         ["mom", "dad", "father", "mother", "sister", "brother", "parents", "family"]),
]


def infer_situation(text: str) -> list[str]:
    """根据文本关键词推断情境; 返回至多 2 个标签"""
    t = text.lower()
    hits: list[str] = []
    for sit, kws in SITUATION_RULES:
        for kw in kws:
            if re.search(r"\b" + kw + r"\b", t) if " " not in kw and "." not in kw else re.search(kw, t):
                hits.append(sit)
                break
    if not hits:
        hits = ["coffeehouse"]  # 默认兜底
    return hits[:2]


# ==== 风格推断 =====================================================
# 与 js/app.js 中的 STYLES 严格一致
ICONIC_LINES = {
    "how you doin", "we were on a break", "pivot", "smelly cat",
    "could i be any more", "oh my god", "unagi", "my sandwich",
    "i'll be there for you",
}

ROMANTIC_KWS = ["love", "kiss", "miss you", "soul mate", "forever", "heart", "sweetheart", "honey"]
EMOTIONAL_KWS = ["oh my god", "unbelievable", "!!", "what?!", "no way", "shut up", "i can't", "damn"]
SARCASM_KWS = ["yeah right", "as if", "sure thing", "whatever", "could you be any", "like i care"]
DEEP_KWS = ["i think", "i feel", "what if", "meaning of", "the truth is", "i realized"]
SLAPSTICK_KWS = ["joey", "cheesecake", "sandwich", "smelly cat", "pivot", "unagi"]


def infer_style(text: str, speaker: str | None = None) -> list[str]:
    t = text.lower()
    styles: list[str] = []

    if any(k in t for k in ICONIC_LINES):
        styles.append("iconic")

    # 情绪爆发: 感叹号多 / 全大写词 / 关键词
    if t.count("!") >= 2 or re.search(r"\b[A-Z]{3,}\b", text) or any(k in t for k in EMOTIONAL_KWS):
        styles.append("emotional")

    if any(k in t for k in ROMANTIC_KWS):
        styles.append("romantic")

    if any(k in t for k in SARCASM_KWS):
        styles.append("sarcasm")

    if any(k in t for k in DEEP_KWS) and len(text) > 60:
        styles.append("deep-talk")

    if speaker == "Joey" and any(k in t for k in SLAPSTICK_KWS):
        styles.append("slapstick")

    if not styles:
        styles.append("daily-talk")
    # 去重保序
    seen, out = set(), []
    for s in styles:
        if s not in seen:
            seen.add(s); out.append(s)
    return out[:3]


# ==== 难度判定 =====================================================
COMMON_BASIC = {
    # 高频虚词 + 最常见实词; 在此表内默认 basic
    "a","an","the","i","you","he","she","we","they","me","him","her","us","them",
    "my","your","his","its","our","their","this","that","these","those",
    "is","am","are","was","were","be","been","being","have","has","had","do","does","did",
    "will","would","can","could","should","may","might","must","shall",
    "and","or","but","so","if","because","when","where","what","who","how","why",
    "not","no","yes","ok","okay","well","oh","uh","um","hey","hi","hello","bye","yeah","yep","nope",
    "go","get","make","take","come","see","know","think","want","say","tell","ask","give","find",
    "good","bad","big","small","new","old","nice","cool","great","fine","sure","right","wrong",
    "here","there","now","then","today","tomorrow","yesterday","later","soon",
    "one","two","three","four","five","ten","first","last","next",
    "man","woman","guy","girl","boy","kid","friend","mom","dad","baby","house","home","door","car",
    "day","night","time","week","month","year","thing","stuff","way","reason","idea",
}

ADVANCED_HINT = {
    # 长度 >= 8 或带特定后缀时视为 adv; 此表保底
    "consequently","nevertheless","furthermore","unfortunately","inevitably",
    "sophisticated","embarrassed","humiliated","devastated","overwhelming",
    "indisputably","extraordinary","pretentious","intellectual","metaphysical",
}


def guess_word_level(word: str) -> str:
    w = word.lower()
    if w in COMMON_BASIC:
        return "basic"
    if w in ADVANCED_HINT:
        return "adv"
    if len(w) <= 4:
        return "basic"
    if len(w) <= 7:
        return "mid"
    return "adv"


def guess_sentence_level(text: str) -> str:
    """句子难度: 基于平均词长 + 词数"""
    words = re.findall(r"[A-Za-z']+", text)
    if not words:
        return "basic"
    avg_len = sum(len(w) for w in words) / len(words)
    n = len(words)
    if n <= 8 and avg_len <= 4.5:
        return "basic"
    if n <= 18 and avg_len <= 6:
        return "mid"
    return "adv"


# ==== tag 推断 ====================================================
TAG_RULES: list[tuple[str, list[str]]] = [
    ("classic",  ["pivot", "we were on a break", "how you doin", "smelly cat", "unagi"]),
    ("love",     ["love", "kiss", "married", "wedding", "soul mate"]),
    ("funny",    ["joey", "chandler", "sandwich", "cheesecake"]),
    ("emotion",  ["cry", "tear", "sad", "angry", "scared"]),
    ("crush",    ["crush", "like him", "like her", "into you"]),
    ("daily",    []),  # 兜底
]


def infer_tags(text: str) -> list[str]:
    t = text.lower()
    tags = [name for name, kws in TAG_RULES if kws and any(k in t for k in kws)]
    if not tags:
        tags = ["daily"]
    return tags[:3]


# ==== JSON -> JS 写出工具 ==========================================

def js_dump_array(arr: list, var_name: str, header: str = "", compact: bool = True) -> str:
    """把 python 列表转成 window.XXX = [ ... ] 形式的 JS 代码
    compact=True: 每条记录一行 (节省体积 60%+)
    """
    import json
    if compact:
        lines = [json.dumps(item, ensure_ascii=False, separators=(",", ":")) for item in arr]
        body = "[\n" + ",\n".join(lines) + "\n]"
    else:
        body = json.dumps(arr, ensure_ascii=False, indent=2)
    return f"{header}\nwindow.{var_name} = {body};\n"


def js_dump_object(obj: dict, var_name: str, header: str = "", compact: bool = True) -> str:
    import json
    if compact:
        body = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    else:
        body = json.dumps(obj, ensure_ascii=False, indent=2)
    return f"{header}\nwindow.{var_name} = {body};\n"
