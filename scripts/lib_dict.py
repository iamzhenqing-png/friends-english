#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lib_dict.py — 音标 + 中文释义查询

策略:
  1) 音标: CMU Pronouncing Dictionary (ARPAbet -> IPA 简化转换)
     首次运行时从 CMU 镜像下载到 scripts/cache/cmudict-0.7b 并解析
  2) 中文释义:
     - 优先查 scripts/cache/ecdict.csv (可选, 用户自备; 见 README)
     - 否则查内置高频 seed 词典 (含 ~400 词)
     - 仍无则返回空 meaning, 不阻塞构建
"""
from __future__ import annotations
import os
import re
import sys
import csv
import gzip
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
CACHE.mkdir(exist_ok=True, parents=True)

# ==== CMU dict ====================================================
CMU_URL = "https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict"
CMU_FILE = CACHE / "cmudict.dict"

# ARPAbet -> IPA (简化版, 足够展示)
ARPA2IPA = {
    "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ",
    "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "EH": "e", "ER": "ɜr",
    "EY": "eɪ", "F": "f", "G": "ɡ", "HH": "h", "IH": "ɪ", "IY": "iː",
    "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ",
    "OW": "oʊ", "OY": "ɔɪ", "P": "p", "R": "r", "S": "s", "SH": "ʃ",
    "T": "t", "TH": "θ", "UH": "ʊ", "UW": "uː", "V": "v", "W": "w",
    "Y": "j", "Z": "z", "ZH": "ʒ",
}

_cmu_cache: dict[str, str] | None = None


def _ensure_cmu():
    if not CMU_FILE.exists():
        print(f"  [dl  ] 首次下载 CMU dict ...")
        req = urllib.request.Request(CMU_URL, headers={"User-Agent": "friends-english-builder/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            CMU_FILE.write_bytes(r.read())
        print(f"  [ok  ] CMU dict 缓存 -> {CMU_FILE.name}")


def _load_cmu() -> dict[str, str]:
    global _cmu_cache
    if _cmu_cache is not None:
        return _cmu_cache
    _ensure_cmu()
    d: dict[str, str] = {}
    with open(CMU_FILE, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith(";;;"):
                continue
            # 格式: "HELLO  HH AH0 L OW1"
            parts = line.split()
            if len(parts) < 2:
                continue
            word = parts[0].lower()
            # 同一个词多个发音时 word 会带 (1)/(2), 只取第一版
            if "(" in word:
                continue
            phones = parts[1:]
            ipa_parts: list[str] = []
            for p in phones:
                # 去掉重音数字 0/1/2
                stress = ""
                core = re.sub(r"[0-9]", "", p)
                if core in ARPA2IPA:
                    seg = ARPA2IPA[core]
                    if p.endswith("1"):
                        seg = "ˈ" + seg
                    elif p.endswith("2"):
                        seg = "ˌ" + seg
                    ipa_parts.append(seg)
            d[word] = "/" + "".join(ipa_parts) + "/"
    _cmu_cache = d
    return d


def phonetic(word: str) -> str:
    w = word.lower().strip()
    if not w:
        return ""
    # 短语: 单独查每个词拼起来
    if " " in w or "-" in w:
        parts = re.split(r"[\s\-]+", w)
        segs = [phonetic(p) for p in parts if p]
        return " ".join(s.strip("/") for s in segs if s)
    d = _load_cmu()
    return d.get(w, "")


# ==== 中文释义 =====================================================
SEED_CN = {
    # 最常见 ~200 高频词; 没时间查完整离线词典时的保底
    "okay": "好的；行", "guy": "家伙；男人（口语）", "stuff": "东西；玩意",
    "you know": "你知道的", "i mean": "我是说", "actually": "实际上；其实",
    "come on": "拜托；加油", "pretty": "相当；漂亮的", "home": "家",
    "totally": "完全地；绝对", "kind of": "有点；有几分", "sort of": "有点；差不多",
    "whatever": "随便；无所谓", "seriously": "认真地；真的吗", "basically": "基本上",
    "no way": "不可能；没门", "shut up": "闭嘴（常表惊讶）", "yeah right": "是啊，才怪",
    "dude": "哥们；伙计", "oh my god": "我的天啊", "later": "稍后",
    "tonight": "今晚", "tomorrow": "明天", "back": "回来；后面",
    "yeah": "是啊", "oh": "哦；天啊", "hey": "嘿；喂", "hi": "嗨",
    "well": "好吧；嗯", "right": "对；右边", "thing": "东西；事情",
    "good": "好的", "bad": "坏的", "great": "极好的", "nice": "好的；友善的",
    "fine": "好的；细的", "sure": "当然；确信的", "cool": "酷的；凉的",
    "love": "爱；喜欢", "like": "喜欢；像", "hate": "恨；讨厌",
    "happy": "高兴的", "sad": "悲伤的", "angry": "生气的", "tired": "疲惫的",
    "hungry": "饥饿的", "thirsty": "口渴的", "sick": "生病的", "bored": "无聊的",
    "funny": "滑稽的；好笑的", "crazy": "疯狂的", "stupid": "愚蠢的", "smart": "聪明的",
    "beautiful": "漂亮的", "cute": "可爱的", "handsome": "英俊的", "hot": "热的；辣的",
    "friend": "朋友", "boyfriend": "男朋友", "girlfriend": "女朋友", "husband": "丈夫",
    "wife": "妻子", "mom": "妈妈", "dad": "爸爸", "sister": "姐妹", "brother": "兄弟",
    "baby": "宝宝", "kid": "孩子", "boy": "男孩", "girl": "女孩", "man": "男人", "woman": "女人",
    "house": "房子", "apartment": "公寓", "room": "房间", "door": "门", "window": "窗",
    "kitchen": "厨房", "bathroom": "浴室", "bed": "床", "couch": "沙发", "tv": "电视",
    "coffee": "咖啡", "tea": "茶", "beer": "啤酒", "wine": "酒", "food": "食物",
    "pizza": "披萨", "sandwich": "三明治", "breakfast": "早餐", "lunch": "午餐", "dinner": "晚餐",
    "work": "工作", "job": "工作", "office": "办公室", "boss": "老板", "money": "钱",
    "date": "约会", "kiss": "亲吻", "marry": "结婚", "wedding": "婚礼", "divorce": "离婚",
    "break": "打破；休息", "break up": "分手", "cheat": "欺骗；作弊",
    "call": "打电话；呼叫", "phone": "电话", "message": "消息", "text": "短信",
    "go": "去", "come": "来", "get": "得到", "take": "拿", "give": "给",
    "see": "看见", "look": "看", "watch": "观看", "hear": "听见", "listen": "听",
    "know": "知道", "think": "认为；想", "feel": "感觉", "want": "想要", "need": "需要",
    "say": "说", "tell": "告诉", "talk": "谈话", "speak": "说话", "ask": "问",
    "make": "制作", "do": "做", "try": "尝试", "help": "帮助", "start": "开始",
    "stop": "停止", "wait": "等", "leave": "离开", "stay": "留下", "sleep": "睡觉",
    "buy": "买", "sell": "卖", "pay": "付款", "spend": "花费",
    "figure out": "想明白；搞清楚", "hang out": "闲逛；一起玩", "deal with": "处理；应付",
    "show up": "出现；露面", "pick up": "接（人/电话）", "drop off": "送到",
    "check it out": "看看这个", "by the way": "顺便说一句", "never mind": "算了；别在意",
    "as if": "才怪；得了吧",
    "crush": "迷恋", "awesome": "棒极了", "weird": "奇怪的", "amazing": "惊人的",
    "terrible": "糟糕的", "awful": "可怕的", "perfect": "完美的",
    "obviously": "显然", "probably": "可能", "maybe": "也许", "definitely": "绝对",
    "honestly": "老实说", "exactly": "确切地", "absolutely": "绝对地",
    "problem": "问题", "question": "问题", "answer": "回答", "reason": "原因", "idea": "主意",
    "story": "故事", "truth": "真相", "lie": "谎言", "secret": "秘密",
    "life": "生活；生命", "world": "世界", "people": "人们", "everyone": "每个人",
    "everything": "一切", "something": "某事", "nothing": "没什么", "anything": "任何事",
    "someone": "某人", "nobody": "没有人", "anybody": "任何人",
    "today": "今天", "tomorrow": "明天", "yesterday": "昨天", "now": "现在",
    "then": "然后；那时", "soon": "很快", "already": "已经", "still": "仍然",
    "pivot": "支点；转动（老友记经典）", "unagi": "鳗鱼（老友记自创概念）",
    "smelly": "臭的", "lobster": "龙虾",
}


# ECDICT 可选离线词库 (用户若自备, 放 scripts/cache/ecdict.csv)
# 官方: https://github.com/skywind3000/ECDICT (CC-BY 4.0)
ECDICT_FILE = CACHE / "ecdict.csv"
_ecdict_cache: dict[str, str] | None = None


def _load_ecdict() -> dict[str, str]:
    global _ecdict_cache
    if _ecdict_cache is not None:
        return _ecdict_cache
    d: dict[str, str] = {}
    if ECDICT_FILE.exists():
        print(f"  [load] ECDICT {ECDICT_FILE.name}")
        with open(ECDICT_FILE, encoding="utf-8", errors="ignore", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                w = (row.get("word") or "").strip().lower()
                tr = (row.get("translation") or "").strip()
                if w and tr:
                    # 取第一条 (以换行或 / 分隔), 控制长度, 并清理所有内部换行
                    first = re.split(r"[\r\n/\\]", tr, maxsplit=1)[0].strip()
                    # 去除 ECDICT 残留的 \n / \t
                    first = first.replace("\\n", " ").replace("\\t", " ").replace("  ", " ").strip()
                    d[w] = first[:40]
        print(f"  [ok  ] ECDICT 载入 {len(d)} 条")
    _ecdict_cache = d
    return d


def meaning(word: str) -> str:
    w = word.lower().strip()
    if not w:
        return ""
    # 1) seed
    if w in SEED_CN:
        return SEED_CN[w]
    # 2) ecdict
    d = _load_ecdict()
    if w in d:
        return d[w]
    # 3) 去掉常见变形后再查
    stems = [re.sub(r"ies$", "y", w), re.sub(r"es$", "", w), re.sub(r"s$", "", w),
             re.sub(r"ed$", "", w), re.sub(r"ing$", "", w), re.sub(r"ing$", "e", w)]
    for s in stems:
        if s and s != w:
            if s in SEED_CN:
                return SEED_CN[s]
            if s in d:
                return d[s]
    return ""  # 留空, 前端会优雅处理


# ==== 词性推断 (超简单规则, 只给无法查到词性时用) =====================
def guess_pos(word: str) -> str:
    w = word.lower()
    if " " in w:
        return "phr."
    if w.endswith("ly"):
        return "adv."
    if w.endswith("ing"):
        return "v."
    if w.endswith("ed"):
        return "v."
    if w.endswith("ion") or w.endswith("ment") or w.endswith("ness") or w.endswith("ity"):
        return "n."
    if w.endswith("ful") or w.endswith("ous") or w.endswith("ive") or w.endswith("able"):
        return "adj."
    return "n./v."


if __name__ == "__main__":
    # 自测
    for w in ["love", "pivot", "sandwich", "embarrassed", "unknown_word"]:
        print(f"{w!r:20s} -> {phonetic(w)!r:30s} | {meaning(w)!r}")
