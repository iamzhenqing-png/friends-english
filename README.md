# Friends English · 老友记学英语

通过《老友记》学地道美式英语 — 高频词汇、经典台词、原声朗读、单词悬浮释义。

> 🎯 **纯静态网页**，打开即用。数据来自 [Emory NLP character-mining](https://github.com/emorynlp/character-mining)（Apache 2.0）。

## 🔗 在线访问

- GitHub Pages: `https://<你的用户名>.github.io/friends-english/`

## ✨ 特性

- **3000+ 高频词汇**：词频基于 10 季真实台词（25 万 token）统计
- **500+ 经典对话**：六人组戏份为主的精选场景，10 季全覆盖
- **四维筛选**：难度 / 情境 / 角色 / 语言风格
- **原声朗读**：浏览器内置 TTS，单词与整段均可播放
- **悬浮查词**：对话中任意单词 hover 即显音标 + 中文释义

## 🖱 使用

直接打开 `index.html` 即可（不需要服务器）。如果浏览器限制 `file://` 加载 JS，请起一个本地静态服务器：

```bash
python3 -m http.server 8765
# 打开 http://127.0.0.1:8765/
```

## 🛠 数据构建管道（可选）

如果你想扩容/重建数据（例如把词表扩到 5000），见 [`scripts/README.md`](./scripts/README.md)。

简而言之：

```bash
cd scripts
python3 build_all.py --dialogues 1000 --words 5000
```

## 📁 目录结构

```
.
├── index.html          # 入口
├── css/style.css       # 样式
├── js/app.js           # 应用逻辑
├── data/               # 三个数据文件 (自动生成)
│   ├── words.js
│   ├── dialogues.js
│   └── dict.js
└── scripts/            # 数据构建管道 (Python 标准库)
```

## 📜 许可与致谢

- 本项目代码：MIT
- 剧本数据：[Emory NLP character-mining](https://github.com/emorynlp/character-mining)（Apache 2.0）
- 中文释义：[ECDICT](https://github.com/skywind3000/ECDICT)（CC-BY 4.0）
- 音标：[CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict)

> *Friends* 剧中人物与台词版权归原作者 / NBC / Warner Bros 所有，本项目仅作非商业学习用途。

---

<p align="center"><i>"I'll be there for you" — The Rembrandts 💜</i></p>
