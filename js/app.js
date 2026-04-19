/* ============== 老友记英语学习 - 主逻辑 ============== */
(function () {
  "use strict";

  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));

  /* -------------- 应用状态 -------------- */
  const state = {
    activeTab: "words",     // words / dialogues
    keyword: "",
    level: "all",           // basic / mid / adv
    situation: "all",       // coffeehouse / apartment-meal / dating / ...
    character: "all",       // Ross / Rachel / Monica / Chandler / Joey / Phoebe
    style: "all"            // daily-talk / emotional / sarcasm / ...
  };

  /* -------------- 筛选项配置 -------------- */
  const LEVELS = ["all", "basic", "mid", "adv"];
  const LEVEL_NAME = { all: "全部", basic: "🟢 初级", mid: "🟠 中级", adv: "🔴 高级" };
  const LEVEL_BADGE = { basic: "初", mid: "中", adv: "高" };

  const SITUATIONS = [
    "all", "coffeehouse", "apartment-meal", "dating", "fight-breakup",
    "wedding", "baby", "workplace", "party", "holiday",
    "travel", "embarrassing", "family"
  ];
  const SITUATION_NAME = {
    all: "全部",
    "coffeehouse": "☕ 咖啡馆闲聊",
    "apartment-meal": "🍽 公寓聚餐",
    "dating": "💕 约会搭讪",
    "fight-breakup": "💔 吵架分手",
    "wedding": "💍 求婚婚礼",
    "baby": "👶 怀孕育儿",
    "workplace": "💼 职场烦恼",
    "party": "🎉 派对活动",
    "holiday": "🦃 节日特辑",
    "travel": "✈️ 旅行在外",
    "embarrassing": "🎭 尴尬囧事",
    "family": "👨‍👩‍👦 家庭关系"
  };

  const CHARACTERS = ["all", "Ross", "Rachel", "Monica", "Chandler", "Joey", "Phoebe"];
  const CHARACTER_NAME = {
    all: "全部",
    "Ross":     "🦕 Ross",
    "Rachel":   "👗 Rachel",
    "Monica":   "🍝 Monica",
    "Chandler": "😏 Chandler",
    "Joey":     "🎭 Joey",
    "Phoebe":   "🎸 Phoebe"
  };

  const STYLES = [
    "all", "daily-talk", "emotional", "sarcasm", "romantic",
    "iconic", "deep-talk", "slapstick"
  ];
  const STYLE_NAME = {
    all: "全部",
    "daily-talk": "💬 日常口语",
    "emotional":  "🔥 情绪爆发",
    "sarcasm":    "😂 吐槽讽刺",
    "romantic":   "🍭 甜蜜情话",
    "iconic":     "🎯 金句名台词",
    "deep-talk":  "🤔 深度对话",
    "slapstick":  "🤪 搞笑滑稽"
  };

  /* -------------- 语音播放 (Web Speech API) -------------- */
  let currentUtter = null;
  const speak = (text, btn) => {
    if (!("speechSynthesis" in window)) {
      alert("你的浏览器不支持语音合成，请用 Chrome/Edge/Safari 打开。");
      return;
    }
    if (btn && btn.classList.contains("playing")) {
      window.speechSynthesis.cancel();
      btn.classList.remove("playing");
      currentUtter = null;
      return;
    }
    window.speechSynthesis.cancel();
    $$(".play-btn.playing").forEach(b => b.classList.remove("playing"));

    const u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US";
    u.rate = 0.95;
    u.pitch = 1.0;

    const voices = window.speechSynthesis.getVoices();
    const preferred =
      voices.find(v => /en-US/i.test(v.lang) && /female|samantha|karen|zira/i.test(v.name)) ||
      voices.find(v => /en-US/i.test(v.lang)) ||
      voices.find(v => /^en/i.test(v.lang));
    if (preferred) u.voice = preferred;

    if (btn) btn.classList.add("playing");
    u.onend = u.onerror = () => { if (btn) btn.classList.remove("playing"); currentUtter = null; };
    currentUtter = u;
    window.speechSynthesis.speak(u);
  };

  if ("speechSynthesis" in window) {
    window.speechSynthesis.onvoiceschanged = () => {};
  }

  /* -------------- 高亮 / 转义 -------------- */
  const escapeHtml = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[c]));
  const escapeReg = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  const highlight = (text, kw) => {
    if (!kw) return escapeHtml(text);
    const re = new RegExp(`(${escapeReg(kw)})`, "ig");
    return escapeHtml(text).replace(re, '<mark style="background:#ffeb94;color:#2b1d14;border-radius:3px;padding:0 2px;">$1</mark>');
  };

  const makeInteractive = (sentence) => {
    return escapeHtml(sentence).replace(/([A-Za-z']+)/g, (m) => {
      return `<span class="hover-word" data-w="${m.toLowerCase()}">${m}</span>`;
    });
  };

  /* -------------- 渲染：筛选条 chip -------------- */
  const renderChips = (containerId, list, current, nameMap) => {
    const el = document.getElementById(containerId);
    if (!el) return;
    el.innerHTML = list.map(t =>
      `<button class="chip ${t === current ? "active" : ""}" data-filter="${containerId}" data-value="${t}">${nameMap[t] || t}</button>`
    ).join("");
  };

  /* -------------- 小标签渲染工具 -------------- */
  const renderLevelBadge = (level) =>
    level ? `<span class="level-badge level-${level}">${LEVEL_BADGE[level] || level}</span>` : "";

  const renderSituationTags = (situations) =>
    (situations || []).map(s => `<span class="meta-tag situation-tag">${SITUATION_NAME[s] || s}</span>`).join("");

  const renderCharacterTags = (chars) =>
    (chars || []).filter(c => c && c !== "all").map(c => `<span class="meta-tag character-tag">${CHARACTER_NAME[c] || c}</span>`).join("");

  const renderStyleTags = (styles) =>
    (styles || []).map(s => `<span class="meta-tag style-tag">${STYLE_NAME[s] || s}</span>`).join("");

  /* -------------- 渲染：词汇卡片 -------------- */
  const renderWordCard = (w, kw) => {
    const ex = (w.examples && w.examples[0]) || null;
    const tags = `${renderSituationTags(w.situation)}${renderCharacterTags(w.character)}${renderStyleTags(w.style)}`;
    return `
      <div class="word-card" data-word="${w.word}">
        <div class="word-head">
          <div class="word-title">${renderLevelBadge(w.level)}${highlight(w.word, kw)}</div>
          <div style="display:flex;gap:8px;align-items:center;">
            <span class="word-freq">×${w.freq}</span>
            <button class="play-btn" data-speak="${escapeHtml(w.word)}" title="朗读">▶</button>
          </div>
        </div>
        <div class="word-phonetic">${w.phonetic || ""}</div>
        <div>
          <span class="word-pos">${w.pos}</span>
          <span class="word-meaning">${highlight(w.meaning, kw)}</span>
        </div>
        ${tags ? `<div style="margin-top:8px;">${tags}</div>` : ""}
        ${ex ? `
          <div class="word-example">
            <div class="word-example-en">
              <button class="play-btn" data-speak="${escapeHtml(ex.en)}" style="width:22px;height:22px;font-size:9px;vertical-align:middle;margin-right:6px;">▶</button>
              ${makeInteractive(ex.en)}
            </div>
            <div class="word-example-zh">${escapeHtml(ex.zh)}</div>
            <div class="word-example-meta">${ex.s}·${ex.e} — ${ex.c}</div>
          </div>
        ` : ""}
      </div>`;
  };

  /* -------------- 渲染：对话卡片 -------------- */
  const renderDialogueCard = (d, kw) => {
    const linesHtml = d.lines.map(l => `
      <div class="line">
        <div class="line-character char-${escapeHtml(l.c)}">${escapeHtml(l.c)}:</div>
        <div class="line-content">
          <div class="line-en">
            <button class="play-btn" data-speak="${escapeHtml(l.en)}" style="width:24px;height:24px;font-size:10px;vertical-align:middle;margin-right:6px;">▶</button>
            ${makeInteractive(l.en)}
          </div>
          <div class="line-zh">${escapeHtml(l.zh)}</div>
        </div>
      </div>
    `).join("");

    const fullEn = d.lines.map(l => `${l.c}: ${l.en}`).join(". ");
    const tags = `${renderSituationTags(d.situation)}${renderCharacterTags(d.character)}${renderStyleTags(d.style)}`;

    return `
      <div class="dialogue-card">
        <div class="dialogue-header">
          <div style="flex:1;">
            ${renderLevelBadge(d.level)}
            <span class="episode-badge">${d.s}·${d.e}</span>
            <span class="dialogue-title" style="margin-left:8px;">${highlight(d.title, kw)}</span>
          </div>
          <div class="dialogue-meta">
            <button class="play-btn" data-speak="${escapeHtml(fullEn)}" title="朗读整段">▶ 整段</button>
          </div>
        </div>
        ${d.summary ? `<div class="dialogue-summary">${escapeHtml(d.summary)}</div>` : ""}
        ${tags ? `<div style="margin-bottom:12px;">${tags}</div>` : ""}
        <div>${linesHtml}</div>
      </div>`;
  };

  /* -------------- 通用四维筛选 -------------- */
  const matchesFilters = (item) => {
    if (state.level !== "all" && item.level !== state.level) return false;
    if (state.situation !== "all" && !(item.situation || []).includes(state.situation)) return false;
    if (state.character !== "all" && !(item.character || []).includes(state.character)) return false;
    if (state.style !== "all" && !(item.style || []).includes(state.style)) return false;
    return true;
  };

  /* -------------- 筛选 -------------- */
  const filterWords = () => {
    const kw = state.keyword.toLowerCase().trim();
    return window.WORDS_DATA
      .filter(w => {
        if (!matchesFilters(w)) return false;
        if (!kw) return true;
        if (w.word.toLowerCase().includes(kw)) return true;
        if (w.meaning.toLowerCase().includes(kw)) return true;
        if ((w.examples || []).some(e => e.en.toLowerCase().includes(kw) || e.zh.includes(kw))) return true;
        return false;
      })
      .sort((a, b) => (b.freq || 0) - (a.freq || 0));
  };

  const filterDialogues = () => {
    const kw = state.keyword.toLowerCase().trim();
    return window.DIALOGUES_DATA.filter(d => {
      if (!matchesFilters(d)) return false;
      if (!kw) return true;
      if (d.title.toLowerCase().includes(kw)) return true;
      if ((d.summary || "").includes(kw)) return true;
      if (d.lines.some(l => l.en.toLowerCase().includes(kw) || l.zh.includes(kw) || l.c.toLowerCase().includes(kw))) return true;
      return false;
    });
  };

  /* -------------- 主渲染 -------------- */
  const render = () => {
    $$(".tab").forEach(t => t.classList.toggle("active", t.dataset.tab === state.activeTab));

    // 四组筛选条
    renderChips("filter-level",     LEVELS,     state.level,     LEVEL_NAME);
    renderChips("filter-situation", SITUATIONS, state.situation, SITUATION_NAME);
    renderChips("filter-character", CHARACTERS, state.character, CHARACTER_NAME);
    renderChips("filter-style",     STYLES,     state.style,     STYLE_NAME);

    const content = $("#content");
    const info = $("#result-info");
    const kw = state.keyword.trim();

    if (state.activeTab === "words") {
      const list = filterWords();
      info.innerHTML = kw
        ? `搜索 "<b>${escapeHtml(kw)}</b>" — 命中 <b>${list.length}</b> 个词汇`
        : `共 <b>${list.length}</b> 个高频词汇 · 按频次排序`;

      if (!list.length) {
        content.innerHTML = emptyHtml("没有找到匹配词汇", "换个筛选条件，或试试关键词：crush、pivot、lobster");
      } else {
        content.innerHTML = `<div class="words-grid">${list.map(w => renderWordCard(w, kw)).join("")}</div>`;
      }
    } else {
      const list = filterDialogues();
      info.innerHTML = kw
        ? `搜索 "<b>${escapeHtml(kw)}</b>" — 命中 <b>${list.length}</b> 段对话`
        : `共 <b>${list.length}</b> 段经典对话 · 涵盖 S01-S10`;

      if (!list.length) {
        content.innerHTML = emptyHtml("没有找到匹配对话", "换个筛选条件试试，或搜索：break、pivot、proposal");
      } else {
        content.innerHTML = `<div class="dialogues-list">${list.map(d => renderDialogueCard(d, kw)).join("")}</div>`;
      }
    }
  };

  const emptyHtml = (title, hint) => `
    <div class="empty">
      <div class="empty-icon">☕</div>
      <div class="empty-title">${title}</div>
      <div class="empty-hint">${hint}</div>
    </div>`;

  /* -------------- Tooltip 悬浮释义 -------------- */
  const tooltip = $("#tooltip");
  let tooltipTimer = null;

  const showTooltip = (target) => {
    const raw = target.dataset.w || target.textContent;
    const hit = window.lookupWord && window.lookupWord(raw);
    if (!hit) return;

    tooltip.innerHTML = `
      <div class="tt-word">
        ${escapeHtml(hit.word)}
        <button class="play-btn" data-speak="${escapeHtml(hit.word)}" style="width:22px;height:22px;font-size:9px;background:#4a3a2e;color:#ffbc89;">▶</button>
      </div>
      ${hit.phonetic ? `<div class="tt-phon">${hit.phonetic}</div>` : ""}
      <div><span class="tt-pos">${hit.pos || ""}</span><span class="tt-meaning">${escapeHtml(hit.meaning)}</span></div>
      ${hit.source && hit.source.includes("stem") ? `<div class="tt-hint">基于词根 "${hit.word}"</div>` : ""}
    `;

    const rect = target.getBoundingClientRect();
    tooltip.classList.remove("below");
    tooltip.classList.add("show");

    const tRect = tooltip.getBoundingClientRect();
    let top = rect.top - tRect.height - 10;
    let left = rect.left;

    if (top < 8) {
      top = rect.bottom + 10;
      tooltip.classList.add("below");
    }
    if (left + tRect.width > window.innerWidth - 8) {
      left = window.innerWidth - tRect.width - 8;
    }
    if (left < 8) left = 8;

    tooltip.style.top = top + "px";
    tooltip.style.left = left + "px";
  };

  const hideTooltip = () => { tooltip.classList.remove("show"); };

  /* -------------- 事件绑定 -------------- */
  const bindEvents = () => {
    const searchEl = $("#search");
    let deb = null;
    searchEl.addEventListener("input", e => {
      clearTimeout(deb);
      deb = setTimeout(() => {
        state.keyword = e.target.value;
        render();
      }, 120);
    });

    document.addEventListener("click", e => {
      const tab = e.target.closest(".tab");
      if (tab) { state.activeTab = tab.dataset.tab; render(); return; }

      const chip = e.target.closest(".chip");
      if (chip && chip.dataset.filter) {
        const key = chip.dataset.filter;
        const v = chip.dataset.value;
        if (key === "filter-level")     state.level = v;
        if (key === "filter-situation") state.situation = v;
        if (key === "filter-character") state.character = v;
        if (key === "filter-style")     state.style = v;
        render();
        return;
      }

      const playBtn = e.target.closest(".play-btn");
      if (playBtn && playBtn.dataset.speak) {
        e.stopPropagation();
        speak(playBtn.dataset.speak, playBtn);
        return;
      }

      const hw = e.target.closest(".hover-word");
      if (hw) { speak(hw.textContent); }
    });

    document.addEventListener("mouseover", e => {
      const hw = e.target.closest(".hover-word");
      if (hw) {
        clearTimeout(tooltipTimer);
        tooltipTimer = setTimeout(() => showTooltip(hw), 120);
      }
    });
    document.addEventListener("mouseout", e => {
      const hw = e.target.closest(".hover-word");
      if (hw) {
        clearTimeout(tooltipTimer);
        hideTooltip();
      }
    });

    window.addEventListener("scroll", hideTooltip, { passive: true });
  };

  /* -------------- 启动 -------------- */
  document.addEventListener("DOMContentLoaded", () => {
    $("#stat-words").textContent = window.WORDS_DATA.length;
    $("#stat-dialogues").textContent = window.DIALOGUES_DATA.length;
    $("#stat-episodes").textContent = new Set(window.DIALOGUES_DATA.map(d => `${d.s}${d.e}`)).size;

    bindEvents();
    render();

    if ("speechSynthesis" in window) window.speechSynthesis.getVoices();
  });
})();
