import os
import shutil
import subprocess
import tempfile
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HTML_CONTENT = r"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LVZH CUTS - Студия нарезок</title>
  <style>
    :root {
      --bg: #0b0c10;
      --surface: #12141b;
      --surface-2: #181b24;
      --border: #252936;
      --text: #f3f4f6;
      --muted: #8b92a5;
      --accent: #3b82f6;
      --accent-soft: rgba(59, 130, 246, 0.14);
      --ok: #22c55e;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      min-height: 100vh;
      line-height: 1.45;
    }

    .topbar {
      height: 56px;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 0 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      position: sticky;
      top: 0;
      z-index: 20;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .brand-logo {
      width: 32px;
      height: 32px;
      border-radius: 8px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      display: grid;
      place-items: center;
    }

    .brand-name {
      font-size: 15px;
      font-weight: 700;
      letter-spacing: 0.4px;
    }

    .brand-tag {
      font-size: 12px;
      color: var(--muted);
    }

    .nav-tabs {
      display: flex;
      gap: 6px;
      background: var(--bg);
      padding: 4px;
      border-radius: 10px;
      border: 1px solid var(--border);
    }

    .nav-tab {
      background: transparent;
      border: none;
      color: var(--muted);
      font-size: 13px;
      font-weight: 500;
      padding: 6px 14px;
      border-radius: 7px;
      cursor: pointer;
    }

    .nav-tab.active {
      background: var(--surface-2);
      color: var(--text);
    }

    .container {
      max-width: 1180px;
      margin: 0 auto;
      padding: 20px;
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      gap: 20px;
    }

    @media (max-width: 960px) {
      .container {
        grid-template-columns: 1fr;
      }
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px;
      margin-bottom: 16px;
    }

    .card-title {
      font-size: 15px;
      font-weight: 600;
      margin-bottom: 4px;
    }

    .card-sub {
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 14px;
    }

    .seg-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-bottom: 14px;
    }

    .seg-btn {
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--muted);
      padding: 9px 12px;
      border-radius: 9px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
    }

    .seg-btn.active {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--text);
    }

    label {
      display: block;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 6px;
    }

    input[type="text"], select {
      width: 100%;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 10px 12px;
      border-radius: 9px;
      font-size: 13px;
      outline: none;
    }

    input[type="text"]:focus, select:focus {
      border-color: var(--accent);
    }

    .url-box {
      display: flex;
      gap: 8px;
    }

    .btn {
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 9px 14px;
      border-radius: 9px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
    }

    .btn:hover {
      border-color: #3a4156;
    }

    .btn-primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      width: 100%;
      padding: 12px;
      font-weight: 600;
      margin-top: 8px;
    }

    .video-preview-box {
      margin-top: 12px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow: hidden;
      display: none;
    }

    .video-preview-box.visible {
      display: block;
    }

    .video-preview-box video,
    .video-preview-box iframe {
      width: 100%;
      height: 210px;
      border: none;
      display: block;
      background: #000;
    }

    .video-meta {
      padding: 8px 12px;
      font-size: 12px;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-top: 1px solid var(--border);
    }

    .ratio-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-top: 6px;
    }

    .ratio-item {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 9px 6px;
      text-align: center;
      cursor: pointer;
      font-size: 12px;
      color: var(--muted);
    }

    .ratio-item strong {
      display: block;
      font-size: 13px;
      color: var(--text);
      margin-bottom: 2px;
    }

    .ratio-item.active {
      border-color: var(--accent);
      background: var(--accent-soft);
      color: var(--text);
    }

    .bg-filter-row {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      margin-bottom: 10px;
    }

    .pill {
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--muted);
      font-size: 12px;
      padding: 5px 10px;
      border-radius: 99px;
      cursor: pointer;
    }

    .pill.active {
      border-color: var(--accent);
      color: var(--text);
      background: var(--accent-soft);
    }

    .bg-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }

    .bg-card {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 10px;
      cursor: pointer;
      font-size: 12px;
    }

    .bg-card.active {
      border-color: var(--accent);
      background: var(--accent-soft);
    }

    .bg-card .bg-cat {
      font-size: 11px;
      color: var(--muted);
      margin-top: 2px;
    }

    .switch-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 0;
      border-top: 1px solid var(--border);
      margin-top: 10px;
      font-size: 13px;
    }

    .phone-wrap {
      display: flex;
      justify-content: center;
      margin-bottom: 14px;
    }

    .phone {
      width: 280px;
      height: 498px;
      background: #050608;
      border: 2px solid #2b3040;
      border-radius: 24px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      position: relative;
    }

    .split-top {
      flex: 1;
      background: #141720;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 12px;
      text-align: center;
      position: relative;
      overflow: hidden;
    }

    .split-top video {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
      opacity: 0.75;
    }

    .banner-overlay {
      position: relative;
      z-index: 2;
      background: rgba(11, 12, 16, 0.85);
      border: 1px solid rgba(255, 255, 255, 0.16);
      padding: 5px 10px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 600;
      margin-bottom: 8px;
      max-width: 92%;
    }

    .caption-overlay {
      position: relative;
      z-index: 2;
      font-size: 14px;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 6px;
      max-width: 92%;
    }

    .caption-overlay.yellow {
      background: #facc15;
      color: #111;
    }

    .caption-overlay.white-box {
      background: #fff;
      color: #111;
    }

    .caption-overlay.clean {
      color: #fff;
      text-shadow: 0 1px 6px rgba(0, 0, 0, 0.9);
    }

    .split-bottom {
      height: 50%;
      background: #0f121a;
      border-top: 2px solid var(--accent);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      color: var(--muted);
      font-size: 12px;
      gap: 4px;
    }

    .progress-box {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
    }

    .progress-head {
      display: flex;
      justify-content: space-between;
      font-size: 13px;
      font-weight: 600;
      margin-bottom: 10px;
    }

    .step-list {
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 12px;
      color: var(--muted);
    }

    .step-item.done {
      color: var(--text);
    }

    .step-item .mark {
      display: inline-block;
      width: 16px;
      color: var(--ok);
      font-weight: 700;
    }

    .stats-strip {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-top: 12px;
      text-align: center;
    }

    .stat-box {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 8px;
    }

    .stat-box strong {
      display: block;
      font-size: 15px;
    }

    .stat-box span {
      font-size: 11px;
      color: var(--muted);
    }

    .hidden {
      display: none;
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <div class="brand-logo" aria-hidden="true">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
          <path d="M5 5L19 19M19 5L5 19" stroke="#3b82f6" stroke-width="2.4" stroke-linecap="round"/>
          <circle cx="12" cy="12" r="3" fill="#f3f4f6"/>
        </svg>
      </div>
      <div>
        <div class="brand-name">LVZH CUTS</div>
        <div class="brand-tag">Студия нарезок</div>
      </div>
    </div>

    <div class="nav-tabs">
      <button class="nav-tab active" data-tab="studio">Нарезка</button>
      <button class="nav-tab" data-tab="ready">Готовые</button>
      <button class="nav-tab" data-tab="profile">Профиль</button>
    </div>
  </header>

  <main id="tab-studio" class="container">
    <div>
      <div class="card">
        <div class="card-title">Исходное видео</div>
        <div class="card-sub">Вставь ссылку на YouTube / Twitch / Kick или прямой видеофайл</div>

        <div class="seg-row">
          <button class="seg-btn active" id="modeLinkBtn">Ссылка</button>
          <button class="seg-btn" id="modeFileBtn">С устройства</button>
        </div>

        <div id="linkInputWrap">
          <label for="videoUrlInput">Ссылка на видео</label>
          <div class="url-box">
            <input type="text" id="videoUrlInput" placeholder="https://www.youtube.com/watch?v=... или ссылка на .mp4" />
            <button class="btn" id="loadUrlBtn">Показать</button>
          </div>
        </div>

        <div id="fileInputWrap" class="hidden">
          <label for="localVideoFile">Выбрать видеофайл</label>
          <input type="file" id="localVideoFile" accept="video/*" />
        </div>

        <div class="video-preview-box" id="sourcePreviewBox">
          <video id="sourceHtmlVideo" controls muted playsinline class="hidden"></video>
          <iframe id="sourceYtFrame" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen class="hidden"></iframe>
          <div class="video-meta">
            <span id="sourceStatusText">Видео подключено</span>
            <span id="sourceTypeBadge">Источник</span>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-title">Фон снизу и доля экрана</div>
        <div class="card-sub">Сколько места занимает нижний фон и какой геймплей поставить</div>

        <label>Сколько занимает фон снизу</label>
        <div class="ratio-grid" id="ratioGrid">
          <div class="ratio-item active" data-bg="50"><strong>50%</strong>Половина</div>
          <div class="ratio-item" data-bg="60"><strong>60%</strong>Больше фон</div>
          <div class="ratio-item" data-bg="70"><strong>70%</strong>Фокус низ</div>
          <div class="ratio-item" data-bg="0"><strong>0%</strong>Целиком</div>
        </div>

        <div style="margin-top: 14px;">
          <label>Выбор фона</label>
          <div class="bg-filter-row" id="bgFilterRow">
            <button class="pill active" data-cat="all">Все</button>
            <button class="pill" data-cat="subway">Subway Surfers</button>
            <button class="pill" data-cat="gta">GTA</button>
            <button class="pill" data-cat="minecraft">Minecraft</button>
            <button class="pill" data-cat="parkour">Паркур</button>
          </div>
          <div class="bg-grid" id="bgGrid"></div>
        </div>
      </div>

      <div class="card">
        <div class="card-title">Заголовок и субтитры</div>
        <div class="card-sub">Текст плашки сверху, стиль субтитров и количество клипов</div>

        <div style="margin-bottom: 12px;">
          <label for="bannerInput">Заголовок сверху</label>
          <input type="text" id="bannerInput" value="Смотри до конца" />
        </div>

        <div style="margin-bottom: 12px;">
          <label for="captionInput">Пример субтитров</label>
          <input type="text" id="captionInput" value="Этот момент никто не ожидал" />
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
          <div>
            <label for="subStyleSelect">Стиль субтитров</label>
            <select id="subStyleSelect">
              <option value="yellow">Жёлтый капс</option>
              <option value="white-box">Белый с плашкой</option>
              <option value="clean">Обычный текст</option>
            </select>
          </div>
          <div>
            <label for="clipsCountSelect">Сколько роликов сделать</label>
            <select id="clipsCountSelect">
              <option value="3">3 ролика</option>
              <option value="5" selected>5 роликов</option>
              <option value="8">8 роликов</option>
              <option value="10">10 роликов</option>
            </select>
          </div>
        </div>

        <div class="switch-row">
          <span>Подсвечивать активное слово</span>
          <input type="checkbox" id="highlightWordCheck" checked />
        </div>

        <button class="btn btn-primary" id="startCutBtn">Запустить нарезку</button>
      </div>
    </div>

    <div>
      <div class="card">
        <div class="card-title">Предпросмотр вертикального кадра</div>
        <div class="card-sub" id="previewSummary">Фон снизу: 50% · Subway Surfers · 5 роликов</div>

        <div class="phone-wrap">
          <div class="phone">
            <div class="split-top" id="previewTop">
              <video id="mirrorVideo" muted loop playsinline class="hidden"></video>
              <div class="banner-overlay" id="previewBanner">Смотри до конца</div>
              <div class="caption-overlay yellow" id="previewCaption">Этот момент никто не ожидал</div>
            </div>
            <div class="split-bottom" id="previewBottom">
              <strong id="previewBgName">Subway Surfers — Ночной забег</strong>
              <span>Фоновый слой</span>
            </div>
          </div>
        </div>

        <div class="progress-box">
          <div class="progress-head">
            <span id="stageLabel">Готово к запуску</span>
            <span id="percentLabel">0%</span>
          </div>
          <ul class="step-list" id="stepList">
            <li class="step-item" data-step="0"><span class="mark">·</span> Проверка ссылки / файла</li>
            <li class="step-item" data-step="1"><span class="mark">·</span> Извлечение звука</li>
            <li class="step-item" data-step="2"><span class="mark">·</span> Расшифровка речи</li>
            <li class="step-item" data-step="3"><span class="mark">·</span> Поиск ярких моментов</li>
            <li class="step-item" data-step="4"><span class="mark">·</span> Нарезка на части</li>
            <li class="step-item" data-step="5"><span class="mark">·</span> Сборка вертикальных роликов</li>
          </ul>
        </div>

        <div class="stats-strip">
          <div class="stat-box">
            <strong id="statReady">0</strong>
            <span>Готово</span>
          </div>
          <div class="stat-box">
            <strong id="statWork">0</strong>
            <span>В работе</span>
          </div>
          <div class="stat-box">
            <strong id="statTotal">5</strong>
            <span>План</span>
          </div>
        </div>
      </div>
    </div>
  </main>

  <section id="tab-ready" class="container hidden" style="grid-template-columns: 1fr;">
    <div class="card">
      <div class="card-title">Готовые ролики</div>
      <div class="card-sub">Список собранных нарезок из текущей сессии</div>
      <div id="readyList" style="font-size: 13px; color: var(--muted);">Пока нет готовых роликов. Запусти нарезку на первой вкладке.</div>
    </div>
  </section>

  <section id="tab-profile" class="container hidden" style="grid-template-columns: 1fr;">
    <div class="card">
      <div class="card-title">Профиль студии</div>
      <div class="card-sub">Локальная рабочая станция LVZH CUTS</div>
      <p style="font-size: 13px; color: var(--muted);">Режим: Десктопное окно · Без ограничений по количеству черновиков</p>
    </div>
  </section>

  <script>
    const BACKGROUNDS = [
      { id: "sw1", name: "Subway Surfers — Город", cat: "subway" },
      { id: "sw2", name: "Subway Surfers — Метро", cat: "subway" },
      { id: "gta1", name: "GTA — Ночной хайвей", cat: "gta" },
      { id: "gta2", name: "GTA — Трюки на рампе", cat: "gta" },
      { id: "mc1", name: "Minecraft — Паркур в небе", cat: "minecraft" },
      { id: "pk1", name: "Паркур — Крыши города", cat: "parkour" }
    ];

    const STEPS = [
      "Проверка ссылки / файла",
      "Извлечение звука",
      "Расшифровка речи",
      "Поиск ярких моментов",
      "Нарезка на части",
      "Сборка вертикальных роликов"
    ];

    let selectedBg = BACKGROUNDS[0];
    let activeCat = "all";
    let bgPercent = 50;
    let readyClips = [];

    // Переключение вкладок
    document.querySelectorAll(".nav-tab").forEach(btn => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".nav-tab").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        const tab = btn.dataset.tab;
        document.getElementById("tab-studio").classList.toggle("hidden", tab !== "studio");
        document.getElementById("tab-ready").classList.toggle("hidden", tab !== "ready");
        document.getElementById("tab-profile").classList.toggle("hidden", tab !== "profile");
      });
    });

    // Источник: ссылка или файл
    document.getElementById("modeLinkBtn").addEventListener("click", () => {
      document.getElementById("modeLinkBtn").classList.add("active");
      document.getElementById("modeFileBtn").classList.remove("active");
      document.getElementById("linkInputWrap").classList.remove("hidden");
      document.getElementById("fileInputWrap").classList.add("hidden");
    });

    document.getElementById("modeFileBtn").addEventListener("click", () => {
      document.getElementById("modeFileBtn").classList.add("active");
      document.getElementById("modeLinkBtn").classList.remove("active");
      document.getElementById("fileInputWrap").classList.remove("hidden");
      document.getElementById("linkInputWrap").classList.add("hidden");
    });

    function extractYouTubeId(url) {
      const m = url.match(/(?:youtu\.be\/|youtube\.com\/(?:watch\?v=|shorts\/|embed\/))([A-Za-z0-9_-]{11})/);
      return m ? m[1] : null;
    }

    function applyVideoSource(rawUrl, fileObj) {
      const box = document.getElementById("sourcePreviewBox");
      const vid = document.getElementById("sourceHtmlVideo");
      const yt = document.getElementById("sourceYtFrame");
      const mirror = document.getElementById("mirrorVideo");
      const status = document.getElementById("sourceStatusText");
      const badge = document.getElementById("sourceTypeBadge");

      vid.classList.add("hidden");
      yt.classList.add("hidden");
      mirror.classList.add("hidden");

      if (fileObj) {
        const objUrl = URL.createObjectURL(fileObj);
        vid.src = objUrl;
        mirror.src = objUrl;
        vid.classList.remove("hidden");
        mirror.classList.remove("hidden");
        vid.play().catch(() => {});
        mirror.play().catch(() => {});
        status.textContent = fileObj.name;
        badge.textContent = "Локальный файл";
        box.classList.add("visible");
        return;
      }

      const trimmed = (rawUrl || "").trim();
      if (!trimmed) return;

      const ytId = extractYouTubeId(trimmed);
      if (ytId) {
        yt.src = `https://www.youtube.com/embed/${ytId}`;
        yt.classList.remove("hidden");
        status.textContent = `YouTube ID: ${ytId}`;
        badge.textContent = "YouTube";
        box.classList.add("visible");
      } else {
        vid.src = trimmed;
        mirror.src = trimmed;
        vid.classList.remove("hidden");
        mirror.classList.remove("hidden");
        vid.play().catch(() => {});
        mirror.play().catch(() => {});
        status.textContent = trimmed;
        badge.textContent = "Прямая ссылка";
        box.classList.add("visible");
      }
    }

    document.getElementById("loadUrlBtn").addEventListener("click", () => {
      applyVideoSource(document.getElementById("videoUrlInput").value, null);
    });

    document.getElementById("videoUrlInput").addEventListener("change", (e) => {
      applyVideoSource(e.target.value, null);
    });

    document.getElementById("localVideoFile").addEventListener("change", (e) => {
      const f = e.target.files[0];
      if (f) applyVideoSource("", f);
    });

    // Доля фона
    document.querySelectorAll(".ratio-item").forEach(item => {
      item.addEventListener("click", () => {
        document.querySelectorAll(".ratio-item").forEach(r => r.classList.remove("active"));
        item.classList.add("active");
        bgPercent = Number(item.dataset.bg);
        updatePreview();
      });
    });

    // Фильтр и выбор фона
    document.querySelectorAll("#bgFilterRow .pill").forEach(pill => {
      pill.addEventListener("click", () => {
        document.querySelectorAll("#bgFilterRow .pill").forEach(p => p.classList.remove("active"));
        pill.classList.add("active");
        activeCat = pill.dataset.cat;
        renderBgList();
      });
    });

    function renderBgList() {
      const grid = document.getElementById("bgGrid");
      grid.innerHTML = "";
      const list = activeCat === "all" ? BACKGROUNDS : BACKGROUNDS.filter(b => b.cat === activeCat);
      list.forEach(item => {
        const el = document.createElement("div");
        el.className = "bg-card" + (selectedBg.id === item.id ? " active" : "");
        el.innerHTML = `<div>${item.name}</div><div class="bg-cat">${item.cat}</div>`;
        el.addEventListener("click", () => {
          selectedBg = item;
          renderBgList();
          updatePreview();
        });
        grid.appendChild(el);
      });
    }

    function updatePreview() {
      const banner = document.getElementById("bannerInput").value.trim() || "Смотри до конца";
      const caption = document.getElementById("captionInput").value.trim() || "Субтитры";
      const style = document.getElementById("subStyleSelect").value;
      const count = Number(document.getElementById("clipsCountSelect").value);

      document.getElementById("previewBanner").textContent = banner;
      const capEl = document.getElementById("previewCaption");
      capEl.textContent = caption;
      capEl.className = "caption-overlay " + style;

      const botEl = document.getElementById("previewBottom");
      if (bgPercent === 0) {
        botEl.style.display = "none";
      } else {
        botEl.style.display = "flex";
        botEl.style.height = bgPercent + "%";
      }
      document.getElementById("previewBgName").textContent = selectedBg.name;
      document.getElementById("previewSummary").textContent =
        `Фон снизу: ${bgPercent}% · ${selectedBg.name} · ${count} роликов`;
      document.getElementById("statTotal").textContent = count;
    }

    ["bannerInput", "captionInput", "subStyleSelect", "clipsCountSelect"].forEach(id => {
      document.getElementById(id).addEventListener("input", updatePreview);
      document.getElementById(id).addEventListener("change", updatePreview);
    });

    // Запуск нарезки
    let runningTimer = null;
    document.getElementById("startCutBtn").addEventListener("click", () => {
      if (runningTimer) clearInterval(runningTimer);
      const count = Number(document.getElementById("clipsCountSelect").value);
      const banner = document.getElementById("bannerInput").value.trim() || "Нарезка";
      const items = document.querySelectorAll("#stepList .step-item");
      items.forEach(li => {
        li.classList.remove("done");
        li.querySelector(".mark").textContent = "·";
      });

      let idx = 0;
      document.getElementById("statWork").textContent = count;
      document.getElementById("statReady").textContent = 0;

      runningTimer = setInterval(() => {
        if (idx < STEPS.length) {
          items[idx].classList.add("done");
          items[idx].querySelector(".mark").textContent = "✓";
          const pct = Math.round(((idx + 1) / STEPS.length) * 100);
          document.getElementById("stageLabel").textContent = STEPS[idx];
          document.getElementById("percentLabel").textContent = pct + "%";
          idx++;
        } else {
          clearInterval(runningTimer);
          document.getElementById("stageLabel").textContent = "Готово";
          document.getElementById("percentLabel").textContent = "100%";
          document.getElementById("statWork").textContent = 0;
          document.getElementById("statReady").textContent = count;

          const created = [];
          for (let i = 1; i <= count; i++) {
            created.push(`${banner} — часть ${i} (${selectedBg.name})`);
          }
          readyClips = created.concat(readyClips);
          renderReadyList();
        }
      }, 450);
    });

    function renderReadyList() {
      const wrap = document.getElementById("readyList");
      if (!readyClips.length) {
        wrap.textContent = "Пока нет готовых роликов.";
        return;
      }
      wrap.innerHTML = readyClips.map(title =>
        `<div style="padding:10px 12px;border:1px solid var(--border);border-radius:8px;margin-bottom:8px;background:var(--bg);color:var(--text);">${title}</div>`
      ).join("");
    }

    renderBgList();
    updatePreview();
  </script>
</body>
</html>
"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_local_server(directory):
    os.chdir(directory)
    server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def find_app_browser():
    candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def main():
    temp_dir = tempfile.mkdtemp(prefix="lvzh_cuts_")
    index_path = os.path.join(temp_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(HTML_CONTENT)

    server, port = start_local_server(temp_dir)
    url = f"http://127.0.0.1:{port}/index.html"

    try:
        import webview
        webview.create_window(
            "LVZH CUTS - Студия нарезок",
            url,
            width=1280,
            height=820,
            min_size=(960, 680),
            background_color="#0b0c10",
        )
        webview.start()
        server.shutdown()
        return
    except Exception:
        pass

    browser = find_app_browser()
    profile_dir = tempfile.mkdtemp(prefix="lvzh_cuts_profile_")
    if browser:
        proc = subprocess.Popen([
            browser,
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1280,820",
        ])
        try:
            while proc.poll() is None:
                time.sleep(0.5)
        finally:
            server.shutdown()
    else:
        import tkinter as tk
        root = tk.Tk()
        root.title("LVZH CUTS")
        root.geometry("420x160")
        root.configure(bg="#0b0c10")
        tk.Label(root, text="LVZH CUTS запущен", fg="#f3f4f6", bg="#0b0c10", font=("Segoe UI", 13, "bold")).pack(pady=(22, 6))
        tk.Label(root, text=url, fg="#8b92a5", bg="#0b0c10", font=("Segoe UI", 10)).pack()
        tk.Button(root, text="Закрыть", command=root.destroy, bg="#3b82f6", fg="#fff", relief="flat", padx=14, pady=6).pack(pady=14)
        root.mainloop()
        server.shutdown()


if __name__ == "__main__":
    main()
