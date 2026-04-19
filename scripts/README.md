# Friends English 数据构建管道

从 [Emory NLP character-mining](https://github.com/emorynlp/character-mining)（Apache 2.0）拉取《老友记》全 10 季真实剧本 JSON，自动生成项目所需的 `data/words.js` · `data/dialogues.js` · `data/dict.js`。

## ✨ 特性

- **零 Python 依赖**：只用标准库（`urllib`、`json`、`re`、`collections`）
- **真实数据**：词频来自 67,373 句真实台词统计，不是估值
- **六人组筛选**：只保留 Ross/Rachel/Monica/Chandler/Joey/Phoebe 戏份占比 ≥ 60% 的场景
- **质量打分**：对话按"主演比例 + 桥段经典度 + 长度甜区 + 情绪强度"自动打分排序
- **可重入缓存**：JSON 与 CMU 音标字典下载一次后缓存，反复构建速度快
- **安全部署**：覆盖 `data/` 前自动备份到 `data.backup/<timestamp>`

## 🚀 快速开始

```bash
cd scripts

# 一键构建 (默认 600 对话 + 3000 高频词)
python3 build_all.py

# 首次运行会:
#   1. 下载 10 季 JSON 到 scripts/raw/            (~30 MB)
#   2. 下载 CMU 音标字典到 scripts/cache/         (~4 MB)
#   3. 生成中间产物到 scripts/out/
#   4. 备份旧 data/ 到 data.backup/
#   5. 覆盖 data/*.js
```

刷新浏览器即可看到扩容后的内容。

## 📦 脚本说明

| 文件 | 作用 |
|---|---|
| `fetch_emory.py` | 下载 10 季原始 JSON |
| `lib_common.py` | 共享：角色名规范化、情境/风格/标签/难度推断 |
| `lib_dict.py` | 共享：CMU 音标转 IPA、内置中文 seed、ECDICT 查询 |
| `build_dialogues.py` | Emory JSON → `dialogues.js` |
| `build_words.py` | Emory JSON → `words.js`（词频统计） |
| `build_dict.py` | 生成 `dict.js`（含 `lookupWord` 查询函数） |
| `build_all.py` | 一键入口（推荐用这个） |

## ⚙️ 常用选项

```bash
# 只生成到 scripts/out/, 不覆盖 data/ (先预览)
python3 build_all.py --dry-run

# 跳过下载阶段 (raw 已齐时)
python3 build_all.py --no-fetch

# 强制重新下载
python3 build_all.py --force-fetch

# 自定义容量
python3 build_all.py --dialogues 1000 --words 5000
```

单个脚本也能独立运行（方便调试）：

```bash
python3 build_dialogues.py --limit 800 --out /tmp/dialogues.js
python3 build_words.py --limit 5000 --out /tmp/words.js
python3 build_dict.py --out /tmp/dict.js
```

## 🈶 中文释义覆盖率提升（可选）

当前内置 seed 词典 ~200 词，其余词的 `meaning` 字段会留空（前端已容忍）。若想覆盖率提升到 ~90%：

1. 下载 [ECDICT](https://github.com/skywind3000/ECDICT) 的 `ecdict.csv`（CC-BY 4.0）
2. 放到 `scripts/cache/ecdict.csv`
3. 重跑 `python3 build_all.py --no-fetch`

ECDICT 包含 130 万词条，会被自动加载并补全 `words.js` 与 `dict.js` 的中文。

## 🔁 数据源信息

| 项目 | 说明 |
|---|---|
| 原始仓库 | [emorynlp/character-mining](https://github.com/emorynlp/character-mining) |
| 许可证 | Apache 2.0（✅ 可公开部署） |
| 覆盖 | 全 10 季 236 集 |
| 话语总数 | 67,373 |
| 场景数 | 3,107 |
| JSON 大小 | ~30 MB |

## ❓ 常见问题

**Q: 为什么有些句子没有中文？**
A: 自动机翻准确度不够，我宁可留空也不写错。想要完整中文可：
- 方案 A：下载 ECDICT 词典（见上）
- 方案 B：后续再写一个基于 AI 的补翻脚本

**Q: 为什么不用情绪标注？**
A: Emory character-mining 这一份 JSON 本身不含 emotion 字段；另一个姊妹仓库 [emotion-detection](https://github.com/emorynlp/emotion-detection) 才有，但覆盖面不全。本管道改用**规则推断** `style`（基于标点、关键词、说话人），在实用上足够。

**Q: 生成后想回滚？**
A: `data.backup/` 下每次构建都有时间戳备份，直接复制回 `data/` 即可。

## 🗂 目录结构

```
scripts/
├── fetch_emory.py       # 下载
├── lib_common.py        # 共享工具
├── lib_dict.py          # 字典模块
├── build_dialogues.py   # 生成对话
├── build_words.py       # 生成词汇
├── build_dict.py        # 生成字典
├── build_all.py         # 一键入口
├── README.md            # 本文档
├── raw/                 # 下载缓存 (10 JSON, 自动创建)
├── cache/               # 工具缓存 (CMU dict, 自动创建)
└── out/                 # 生成结果 (dry-run 时用于预览)
```
