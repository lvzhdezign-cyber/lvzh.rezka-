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
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Montserrat:wght@700;800&family=Oswald:wght@600;700&family=Roboto+Mono:wght@600;700&family=Unbounded:wght@700;800&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #0b0c10;
      --surface: #12141b;
      --surface-2: #181b24;
      --border: #252936;
      --text: #f3f4f6;
      --muted: #8b92a5;
      --accent: #3b82f6;
      --accent-soft: rgba(59, 130, 246, 0.15);
      --ok: #22c55e;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    body {
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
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
      z-index: 30;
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
      max-width: 1200px;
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

    input[type="text"], textarea, select {
      width: 100%;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 10px 12px;
      border-radius: 9px;
      font-size: 13px;
      font-family: inherit;
      outline: none;
    }

    input[type="text"]:focus, textarea:focus, select:focus {
      border-color: var(--accent);
    }

    input[type="color"] {
      width: 100%;
      height: 38px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 3px;
      cursor: pointer;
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
      margin-top: 10px;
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
      transition: border-color 0.15s;
    }

    .bg-card:hover {
      border-color: #3a4156;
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

    .two-col {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-bottom: 12px;
    }

    .three-col {
      display: grid;
      grid-template-columns: 1fr 1fr 1fr;
      gap: 10px;
      margin-bottom: 12px;
    }

    .switch-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 0;
      border-top: 1px solid var(--border);
      margin-top: 8px;
      font-size: 13px;
    }

    .phone-wrap {
      display: flex;
      justify-content: center;
      margin-bottom: 14px;
    }

    .phone {
      width: 286px;
      height: 508px;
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
      justify-content: space-between;
      padding: 16px 12px;
      text-align: center;
      position: relative;
      overflow: hidden;
    }

    .split-top video,
    .split-top iframe {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      border: none;
      object-fit: cover;
      z-index: 1;
    }

    .banner-overlay {
      position: relative;
      z-index: 3;
      background: rgba(11, 12, 16, 0.88);
      border: 1px solid rgba(255, 255, 255, 0.18);
      padding: 6px 12px;
      border-radius: 7px;
      font-size: 12px;
      font-weight: 700;
      max-width: 94%;
      word-break: break-word;
    }

    .caption-overlay {
      position: relative;
      z-index: 3;
      font-weight: 800;
      padding: 5px 10px;
      border-radius: 7px;
      max-width: 94%;
      word-break: break-word;
    }

    .caption-overlay.box {
      background: #facc15;
      color: #111;
    }

    .caption-overlay.white-box {
      background: #ffffff;
      color: #111;
    }

    .caption-overlay.outline {
      background: transparent;
      text-shadow: -1.5px -1.5px 0 #000, 1.5px -1.5px 0 #000, -1.5px 1.5px 0 #000, 1.5px 1.5px 0 #000, 0 2px 8px #000;
    }

    .split-bottom {
      height: 50%;
      background: #0f121a;
      border-top: 2px solid var(--accent);
      position: relative;
      overflow: hidden;
    }

    .split-bottom canvas,
    .split-bottom video {
      width: 100%;
      height: 100%;
      display: block;
      object-fit: cover;
    }

    .bg-badge {
      position: absolute;
      bottom: 8px;
      left: 8px;
      z-index: 3;
      background: rgba(11, 12, 16, 0.78);
      border: 1px solid rgba(255, 255, 255, 0.14);
      padding: 3px 8px;
      border-radius: 6px;
      font-size: 10px;
      color: var(--text);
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

    /* Список готовых нарезок */
    .ready-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 12px 14px;
      border: 1px solid var(--border);
      border-radius: 10px;
      margin-bottom: 8px;
      background: var(--bg);
      cursor: pointer;
      transition: border-color 0.15s, background 0.15s;
    }

    .ready-item:hover {
      border-color: var(--accent);
      background: var(--surface-2);
    }

    .ready-item-title {
      font-size: 13px;
      font-weight: 600;
      color: var(--text);
    }

    .ready-item-meta {
      font-size: 11px;
      color: var(--muted);
      margin-top: 2px;
    }

    /* Модальное окно просмотра конкретной нарезки */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.78);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 100;
      padding: 20px;
    }

    .modal-backdrop.open {
      display: flex;
    }

    .modal-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      width: 100%;
      max-width: 720px;
      padding: 20px;
      display: grid;
      grid-template-columns: 300px 1fr;
      gap: 20px;
    }

    @media (max-width: 720px) {
      .modal-card {
        grid-template-columns: 1fr;
      }
    }

    .hidden {
      display: none !important;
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
      <button class="nav-tab" data-tab="ready">Готовые (<span id="readyBadgeCount">0</span>)</button>
      <button class="nav-tab" data-tab="profile">Профиль</button>
    </div>
  </header>

  <main id="tab-studio" class="container">
    <div>
      <div class="card">
        <div class="card-title">Исходное видео</div>
        <div class="card-sub">Вставь ссылку на YouTube или прямой видеофайл (.mp4 / .webm)</div>

        <div class="seg-row">
          <button class="seg-btn active" id="modeLinkBtn">Ссылка</button>
          <button class="seg-btn" id="modeFileBtn">С устройства</button>
        </div>

        <div id="linkInputWrap">
          <label for="videoUrlInput">Ссылка на видео</label>
          <div class="url-box">
            <input type="text" id="videoUrlInput" placeholder="https://youtu.be/... или ссылка на видеофайл" />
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
        <div class="card-title">Залипательный фон снизу и доля экрана</div>
        <div class="card-sub">Нажми на любой фон — он сразу запустится в нижней половине кадра</div>

        <label>Сколько занимает фон снизу</label>
        <div class="ratio-grid" id="ratioGrid">
          <div class="ratio-item active" data-bg="50"><strong>50%</strong>Половина</div>
          <div class="ratio-item" data-bg="60"><strong>60%</strong>Больше фон</div>
          <div class="ratio-item" data-bg="70"><strong>70%</strong>Фокус низ</div>
          <div class="ratio-item" data-bg="0"><strong>0%</strong>Целиком</div>
        </div>

        <div style="margin-top: 14px;">
          <label>Выбор залипательного фона</label>
          <div class="bg-filter-row" id="bgFilterRow">
            <button class="pill active" data-cat="all">Все</button>
            <button class="pill" data-cat="subway">Subway Surfers</button>
            <button class="pill" data-cat="gta">GTA</button>
            <button class="pill" data-cat="minecraft">Minecraft</button>
            <button class="pill" data-cat="parkour">Паркур</button>
            <button class="pill" data-cat="custom">Свой файл</button>
          </div>
          <div class="bg-grid" id="bgGrid"></div>

          <div id="customBgUploadWrap" class="hidden" style="margin-top: 10px;">
            <label for="customBgFileInput">Загрузить свой MP4/WebM на фон снизу</label>
            <input type="file" id="customBgFileInput" accept="video/*" />
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-title">Свой текст, шрифт и стиль</div>
        <div class="card-sub">Настрой заголовок сверху, текст субтитров, шрифт и цвет</div>

        <div style="margin-bottom: 12px;">
          <label for="bannerInput">Заголовок сверху (свой текст)</label>
          <input type="text" id="bannerInput" value="Смотри до конца" placeholder="Введи свой заголовок..." />
        </div>

        <div style="margin-bottom: 12px;">
          <label for="captionInput">Текст субтитров (свой текст)</label>
          <textarea id="captionInput" rows="2" placeholder="Введи свой текст субтитров...">Этот момент никто не ожидал</textarea>
        </div>

        <div class="three-col">
          <div>
            <label for="fontFamilySelect">Шрифт</label>
            <select id="fontFamilySelect">
              <option value="'Inter', sans-serif">Inter (Обычный)</option>
              <option value="'Montserrat', sans-serif" selected>Montserrat Жирный</option>
              <option value="'Unbounded', sans-serif">Unbounded Широкий</option>
              <option value="'Oswald', sans-serif">Oswald Высокий</option>
              <option value="Impact, sans-serif">Impact Мем</option>
              <option value="'Roboto Mono', monospace">Roboto Mono</option>
            </select>
          </div>
          <div>
            <label for="subStyleSelect">Оформление текста</label>
            <select id="subStyleSelect">
              <option value="box">Цветная плашка</option>
              <option value="white-box">Белая плашка</option>
              <option value="outline">Текст с обводкой</option>
            </select>
          </div>
          <div>
            <label for="fontSizeSelect">Размер шрифта</label>
            <select id="fontSizeSelect">
              <option value="12">Мелкий (12px)</option>
              <option value="15" selected>Средний (15px)</option>
              <option value="18">Крупный (18px)</option>
              <option value="22">Огромный (22px)</option>
            </select>
          </div>
        </div>

        <div class="three-col">
          <div>
            <label for="textColorInput">Цвет текста / плашки</label>
            <input type="color" id="textColorInput" value="#facc15" />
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
          <div>
            <label for="clipLengthSelect">Длина части</label>
            <select id="clipLengthSelect">
              <option value="15">15 сек</option>
              <option value="30" selected>30 сек</option>
              <option value="45">45 сек</option>
              <option value="60">60 сек</option>
            </select>
          </div>
        </div>

        <div class="switch-row">
          <span>Заглавные буквы (КАПС)</span>
          <input type="checkbox" id="capsCheck" checked />
        </div>

        <button class="btn btn-primary" id="startCutBtn">Запустить нарезку</button>
      </div>
    </div>

    <div>
      <div class="card">
        <div class="card-title">Предпросмотр вертикального кадра</div>
        <div class="card-sub" id="previewSummary">Фон снизу: 50% · Subway Surfers — Город · 5 роликов</div>

        <div class="phone-wrap">
          <div class="phone">
            <div class="split-top" id="previewTop">
              <video id="mirrorVideo" muted loop playsinline class="hidden"></video>
              <iframe id="mirrorYtFrame" allow="autoplay; encrypted-media" class="hidden"></iframe>
              <div class="banner-overlay" id="previewBanner">Смотри до конца</div>
              <div class="caption-overlay box" id="previewCaption">ЭТОТ МОМЕНТ НИКТО НЕ ОЖИДАЛ</div>
            </div>
            <div class="split-bottom" id="previewBottom">
              <canvas id="bgAnimCanvas" width="286" height="254"></canvas>
              <video id="customBgVideo" muted loop playsinline class="hidden"></video>
              <div class="bg-badge" id="previewBgName">Subway Surfers — Город</div>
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
      <div class="card-sub">Нажми на любую нарезку, чтобы открыть её просмотр, поправить текст или скачать клип</div>
      <div id="readyList" style="font-size: 13px; color: var(--muted);">Пока нет готовых роликов. Запусти нарезку на вкладке «Нарезка».</div>
    </div>
  </section>

  <section id="tab-profile" class="container hidden" style="grid-template-columns: 1fr;">
    <div class="card">
      <div class="card-title">Профиль студии</div>
      <div class="card-sub">Локальная рабочая станция LVZH CUTS</div>
      <p style="font-size: 13px; color: var(--muted);">Режим: Отдельное окно приложения · Встроенный генератор фонов и вертикальный рендер клипов</p>
    </div>
  </section>

  <!-- Окно открытия конкретной готовой нарезки -->
  <div class="modal-backdrop" id="clipModal">
    <div class="modal-card">
      <div style="display:flex; justify-content:center;">
        <div class="phone" style="width:270px; height:480px;">
          <div class="split-top">
            <video id="modalTopVideo" muted loop playsinline class="hidden"></video>
            <iframe id="modalTopYt" allow="autoplay; encrypted-media" class="hidden"></iframe>
            <div class="banner-overlay" id="modalBanner">Заголовок</div>
            <div class="caption-overlay box" id="modalCaption">Субтитры</div>
          </div>
          <div class="split-bottom" id="modalBottom">
            <canvas id="modalBgCanvas" width="270" height="240"></canvas>
            <div class="bg-badge" id="modalBgBadge">Фон</div>
          </div>
        </div>
      </div>
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:12px;">
        <div>
          <div class="card-title" id="modalClipTitle">Нарезка #1</div>
          <div class="card-sub" id="modalClipMeta">Таймкод: 00:00 - 00:30</div>

          <div style="margin-bottom:10px;">
            <label for="modalEditBanner">Изменить заголовок этой части</label>
            <input type="text" id="modalEditBanner" />
          </div>
          <div style="margin-bottom:10px;">
            <label for="modalEditCaption">Изменить текст субтитров этой части</label>
            <textarea id="modalEditCaption" rows="2"></textarea>
          </div>
          <button class="btn" id="modalSaveTextBtn" style="width:100%;">Применить текст к этой части</button>
        </div>

        <div style="display:flex; flex-direction:column; gap:8px;">
          <button class="btn btn-primary" id="modalDownloadBtn">Скачать эту нарезку (.webm)</button>
          <button class="btn" id="modalCloseBtn">Закрыть просмотр</button>
        </div>
      </div>
    </div>
  </div>

  <script>
    const BACKGROUNDS = [
      { id: "sw1", name: "Subway Surfers — Город", cat: "subway" },
      { id: "sw2", name: "Subway Surfers — Метро", cat: "subway" },
      { id: "gta1", name: "GTA — Ночной хайвей", cat: "gta" },
      { id: "gta2", name: "GTA — Трюки на рампе", cat: "gta" },
      { id: "mc1", name: "Minecraft — Паркур в небе", cat: "minecraft" },
      { id: "pk1", name: "Паркур — Крыши города", cat: "parkour" },
      { id: "custom1", name: "Свой видеофайл снизу", cat: "custom" }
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
    let currentSource = { type: "none", url: "", ytId: null, fileObj: null };
    let activeModalClipIndex = -1;

    // Вкладки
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

    // Переключение Ссылка / Файл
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
      const mirrorVid = document.getElementById("mirrorVideo");
      const mirrorYt = document.getElementById("mirrorYtFrame");
      const status = document.getElementById("sourceStatusText");
      const badge = document.getElementById("sourceTypeBadge");

      vid.classList.add("hidden");
      yt.classList.add("hidden");
      mirrorVid.classList.add("hidden");
      mirrorYt.classList.add("hidden");

      if (fileObj) {
        const objUrl = URL.createObjectURL(fileObj);
        currentSource = { type: "file", url: objUrl, ytId: null, fileObj };
        vid.src = objUrl;
        mirrorVid.src = objUrl;
        vid.classList.remove("hidden");
        mirrorVid.classList.remove("hidden");
        vid.play().catch(() => {});
        mirrorVid.play().catch(() => {});
        status.textContent = fileObj.name;
        badge.textContent = "Локальный файл";
        box.classList.add("visible");
        return;
      }

      const trimmed = (rawUrl || "").trim();
      if (!trimmed) return;

      const ytId = extractYouTubeId(trimmed);
      if (ytId) {
        const embedUrl = `https://www.youtube.com/embed/${ytId}?autoplay=1&mute=1&loop=1&playlist=${ytId}`;
        currentSource = { type: "youtube", url: trimmed, ytId, fileObj: null };
        yt.src = `https://www.youtube.com/embed/${ytId}`;
        mirrorYt.src = embedUrl;
        yt.classList.remove("hidden");
        mirrorYt.classList.remove("hidden");
        status.textContent = `YouTube ID: ${ytId}`;
        badge.textContent = "YouTube";
        box.classList.add("visible");
      } else {
        currentSource = { type: "direct", url: trimmed, ytId: null, fileObj: null };
        vid.src = trimmed;
        mirrorVid.src = trimmed;
        vid.classList.remove("hidden");
        mirrorVid.classList.remove("hidden");
        vid.play().catch(() => {});
        mirrorVid.play().catch(() => {});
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

    // Свой файл для фона снизу
    document.getElementById("customBgFileInput").addEventListener("change", (e) => {
      const f = e.target.files[0];
      if (!f) return;
      const customVid = document.getElementById("customBgVideo");
      customVid.src = URL.createObjectURL(f);
      customVid.classList.remove("hidden");
      document.getElementById("bgAnimCanvas").classList.add("hidden");
      customVid.play().catch(() => {});
      selectedBg = { id: "custom1", name: f.name, cat: "custom" };
      updatePreview();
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

    // Фильтр фонов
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
          const isCustom = item.cat === "custom";
          document.getElementById("customBgUploadWrap").classList.toggle("hidden", !isCustom);
          if (!isCustom) {
            document.getElementById("customBgVideo").classList.add("hidden");
            document.getElementById("bgAnimCanvas").classList.remove("hidden");
          }
          renderBgList();
          updatePreview();
        });
        grid.appendChild(el);
      });
    }

    function applyTextStylesToElement(el, rawText, styleType, fontFamily, fontSize, colorHex, isCaps) {
      el.textContent = isCaps ? rawText.toUpperCase() : rawText;
      el.style.fontFamily = fontFamily;
      el.style.fontSize = fontSize + "px";
      el.className = "caption-overlay " + styleType;

      if (styleType === "box") {
        el.style.backgroundColor = colorHex;
        el.style.color = "#111111";
      } else if (styleType === "white-box") {
        el.style.backgroundColor = "#ffffff";
        el.style.color = colorHex;
      } else {
        el.style.backgroundColor = "transparent";
        el.style.color = colorHex;
      }
    }

    function updatePreview() {
      const banner = document.getElementById("bannerInput").value.trim() || "Смотри до конца";
      const caption = document.getElementById("captionInput").value.trim() || "Субтитры";
      const style = document.getElementById("subStyleSelect").value;
      const fontFamily = document.getElementById("fontFamilySelect").value;
      const fontSize = Number(document.getElementById("fontSizeSelect").value);
      const colorHex = document.getElementById("textColorInput").value;
      const isCaps = document.getElementById("capsCheck").checked;
      const count = Number(document.getElementById("clipsCountSelect").value);

      const bannerEl = document.getElementById("previewBanner");
      bannerEl.textContent = banner;
      bannerEl.style.fontFamily = fontFamily;

      const capEl = document.getElementById("previewCaption");
      applyTextStylesToElement(capEl, caption, style, fontFamily, fontSize, colorHex, isCaps);

      const botEl = document.getElementById("previewBottom");
      if (bgPercent === 0) {
        botEl.style.display = "none";
      } else {
        botEl.style.display = "block";
        botEl.style.height = bgPercent + "%";
      }
      document.getElementById("previewBgName").textContent = selectedBg.name;
      document.getElementById("previewSummary").textContent =
        `Фон снизу: ${bgPercent}% · ${selectedBg.name} · ${count} роликов`;
      document.getElementById("statTotal").textContent = count;
    }

    [
      "bannerInput",
      "captionInput",
      "fontFamilySelect",
      "subStyleSelect",
      "fontSizeSelect",
      "textColorInput",
      "clipsCountSelect",
      "capsCheck"
    ].forEach(id => {
      document.getElementById(id).addEventListener("input", updatePreview);
      document.getElementById(id).addEventListener("change", updatePreview);
    });

    // Анимация залипательных фонов на Canvas (Subway Surfers, GTA, Minecraft, Паркур)
    function renderBackgroundScene(ctx, w, h, bgId, t) {
      ctx.clearRect(0, 0, w, h);

      if (bgId.startsWith("sw")) {
        // Subway Surfers: 3 рельсовых пути, шпалы, вагоны и бегущий персонаж
        const isMetro = bgId === "sw2";
        ctx.fillStyle = isMetro ? "#0d111a" : "#152238";
        ctx.fillRect(0, 0, w, h);

        const horizon = h * 0.2;
        ctx.fillStyle = "#1f2937";
        ctx.beginPath();
        ctx.moveTo(w * 0.34, horizon);
        ctx.lineTo(w * 0.66, horizon);
        ctx.lineTo(w * 0.96, h);
        ctx.lineTo(w * 0.04, h);
        ctx.closePath();
        ctx.fill();

        ctx.strokeStyle = isMetro ? "#38bdf8" : "#f59e0b";
        ctx.lineWidth = 2;
        [-0.14, 0, 0.14].forEach(off => {
          ctx.beginPath();
          ctx.moveTo(w * (0.5 + off * 0.5), horizon);
          ctx.lineTo(w * (0.5 + off * 2.4), h);
          ctx.stroke();
        });

        const step = (t * 170) % 28;
        ctx.strokeStyle = "rgba(255,255,255,0.22)";
        for (let y = horizon + step; y < h; y += 28) {
          const p = (y - horizon) / (h - horizon);
          const hw = w * (0.16 + p * 0.3);
          ctx.beginPath();
          ctx.moveTo(w / 2 - hw, y);
          ctx.lineTo(w / 2 + hw, y);
          ctx.stroke();
        }

        // Монетки
        ctx.fillStyle = "#facc15";
        for (let i = 0; i < 4; i++) {
          const cy = horizon + ((t * 170 + i * 55) % (h - horizon));
          const p = (cy - horizon) / (h - horizon);
          const cx = w / 2 + Math.sin(i * 2) * (w * 0.22 * p);
          ctx.beginPath();
          ctx.arc(cx, cy, 3 + p * 5, 0, Math.PI * 2);
          ctx.fill();
        }

        // Бегун
        const laneX = w / 2 + Math.sin(t * 2.4) * (w * 0.22);
        const jumpY = Math.abs(Math.sin(t * 5.2)) * 22;
        ctx.fillStyle = "#ef4444";
        ctx.beginPath();
        ctx.arc(laneX, h - 38 - jumpY, 13, 0, Math.PI * 2);
        ctx.fill();
      } else if (bgId.startsWith("gta")) {
        // GTA: ночной хайвей / рампа и спорткар
        ctx.fillStyle = "#090d16";
        ctx.fillRect(0, 0, w, h);

        const horizon = h * 0.28;
        // Огни города на горизонте
        for (let i = 0; i < 14; i++) {
          ctx.fillStyle = i % 2 === 0 ? "#1e293b" : "#0f172a";
          const bh = 18 + (i % 4) * 10;
          ctx.fillRect(i * (w / 14), horizon - bh, w / 15, bh);
        }

        // Асфальт
        ctx.fillStyle = "#18181b";
        ctx.beginPath();
        ctx.moveTo(w * 0.36, horizon);
        ctx.lineTo(w * 0.64, horizon);
        ctx.lineTo(w, h);
        ctx.lineTo(0, h);
        ctx.closePath();
        ctx.fill();

        // Разметка трассы
        ctx.strokeStyle = bgId === "gta2" ? "#f97316" : "#e2e8f0";
        ctx.lineWidth = 3;
        const dashOffset = (t * 240) % 36;
        for (let y = horizon + dashOffset; y < h; y += 36) {
          ctx.beginPath();
          ctx.moveTo(w / 2, y);
          ctx.lineTo(w / 2, y + 14);
          ctx.stroke();
        }

        // Спорткар с задними фарами
        const carX = w / 2 + Math.sin(t * 1.8) * (w * 0.24) - 24;
        const carY = h - 54 + (bgId === "gta2" ? -Math.abs(Math.sin(t * 3)) * 26 : 0);
        ctx.fillStyle = "#2563eb";
        ctx.fillRect(carX, carY, 48, 22);
        ctx.fillStyle = "#ef4444";
        ctx.fillRect(carX + 4, carY + 14, 10, 4);
        ctx.fillRect(carX + 34, carY + 14, 10, 4);
      } else if (bgId.startsWith("mc")) {
        // Minecraft: паркур по блокам в небе
        ctx.fillStyle = "#38bdf8";
        ctx.fillRect(0, 0, w, h);

        // Облака
        ctx.fillStyle = "rgba(255,255,255,0.7)";
        ctx.fillRect(((t * 18) % (w + 80)) - 60, 22, 54, 14);
        ctx.fillRect(((t * 12 + 120) % (w + 80)) - 60, 46, 44, 12);

        // Блоки травы/камня
        for (let i = 0; i < 6; i++) {
          const bx = ((w - ((t * 95 + i * 75) % (w + 70))) - 35);
          const by = h * 0.55 + Math.sin(i * 1.7) * 32;
          ctx.fillStyle = "#78350f";
          ctx.fillRect(bx, by, 42, 26);
          ctx.fillStyle = "#22c55e";
          ctx.fillRect(bx, by, 42, 7);
        }

        // Прыгающий кубический персонаж
        const py = h * 0.44 - Math.abs(Math.sin(t * 4.4)) * 34;
        ctx.fillStyle = "#06b6d4";
        ctx.fillRect(w * 0.34, py, 20, 28);
        ctx.fillStyle = "#fde68a";
        ctx.fillRect(w * 0.34 + 3, py - 12, 14, 12);
      } else {
        // Паркур по крышам города
        ctx.fillStyle = "#111827";
        ctx.fillRect(0, 0, w, h);

        for (let i = 0; i < 4; i++) {
          const rx = ((w - ((t * 110 + i * 110) % (w + 110))) - 55);
          const rh = 70 + (i % 3) * 24;
          ctx.fillStyle = "#1f2937";
          ctx.fillRect(rx, h - rh, 86, rh);
          ctx.fillStyle = "#fbbf24";
          ctx.fillRect(rx + 14, h - rh + 14, 10, 10);
          ctx.fillRect(rx + 46, h - rh + 14, 10, 10);
        }

        const runnerY = h - 98 - Math.abs(Math.sin(t * 4.2)) * 32;
        ctx.fillStyle = "#f97316";
        ctx.beginPath();
        ctx.arc(w * 0.35, runnerY, 11, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    let animTime = 0;
    let lastTs = performance.now();
    function tickBackgrounds(now) {
      const dt = (now - lastTs) / 1000;
      lastTs = now;
      animTime += dt;

      const mainCanvas = document.getElementById("bgAnimCanvas");
      if (!mainCanvas.classList.contains("hidden")) {
        renderBackgroundScene(mainCanvas.getContext("2d"), mainCanvas.width, mainCanvas.height, selectedBg.id, animTime);
      }

      if (document.getElementById("clipModal").classList.contains("open") && activeModalClipIndex >= 0) {
        const clip = readyClips[activeModalClipIndex];
        const mCanvas = document.getElementById("modalBgCanvas");
        renderBackgroundScene(mCanvas.getContext("2d"), mCanvas.width, mCanvas.height, clip.bg.id, animTime);
      }

      requestAnimationFrame(tickBackgrounds);
    }
    requestAnimationFrame(tickBackgrounds);

    // Запуск нарезки
    let runningTimer = null;
    document.getElementById("startCutBtn").addEventListener("click", () => {
      if (runningTimer) clearInterval(runningTimer);
      const count = Number(document.getElementById("clipsCountSelect").value);
      const lenSec = Number(document.getElementById("clipLengthSelect").value);
      const baseBanner = document.getElementById("bannerInput").value.trim() || "Нарезка";
      const baseCaption = document.getElementById("captionInput").value.trim() || "Смотри момент";
      const fontFamily = document.getElementById("fontFamilySelect").value;
      const style = document.getElementById("subStyleSelect").value;
      const fontSize = Number(document.getElementById("fontSizeSelect").value);
      const colorHex = document.getElementById("textColorInput").value;
      const isCaps = document.getElementById("capsCheck").checked;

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
            const startSec = (i - 1) * lenSec;
            const endSec = i * lenSec;
            created.push({
              id: Date.now() + i,
              partNum: i,
              banner: `${baseBanner} (Часть ${i})`,
              caption: baseCaption,
              fontFamily,
              style,
              fontSize,
              colorHex,
              isCaps,
              bg: { ...selectedBg },
              bgPercent,
              startSec,
              endSec,
              source: { ...currentSource }
            });
          }
          readyClips = created.concat(readyClips);
          renderReadyList();
        }
      }, 360);
    });

    function fmtTime(sec) {
      const m = Math.floor(sec / 60);
      const s = sec % 60;
      return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    }

    function renderReadyList() {
      document.getElementById("readyBadgeCount").textContent = readyClips.length;
      const wrap = document.getElementById("readyList");
      if (!readyClips.length) {
        wrap.textContent = "Пока нет готовых роликов. Запусти нарезку на вкладке «Нарезка».";
        return;
      }
      wrap.innerHTML = "";
      readyClips.forEach((clip, index) => {
        const row = document.createElement("div");
        row.className = "ready-item";
        row.innerHTML = `
          <div>
            <div class="ready-item-title">${clip.banner}</div>
            <div class="ready-item-meta">Таймкод: ${fmtTime(clip.startSec)} – ${fmtTime(clip.endSec)} · Фон: ${clip.bg.name} (${clip.bgPercent}%)</div>
          </div>
          <button class="btn" type="button">Открыть</button>
        `;
        row.addEventListener("click", () => openClipModal(index));
        wrap.appendChild(row);
      });
    }

    function openClipModal(index) {
      activeModalClipIndex = index;
      const clip = readyClips[index];
      document.getElementById("modalClipTitle").textContent = clip.banner;
      document.getElementById("modalClipMeta").textContent =
        `Таймкод: ${fmtTime(clip.startSec)} – ${fmtTime(clip.endSec)} · Фон: ${clip.bg.name}`;
      document.getElementById("modalEditBanner").value = clip.banner;
      document.getElementById("modalEditCaption").value = clip.caption;

      const mBanner = document.getElementById("modalBanner");
      mBanner.textContent = clip.banner;
      mBanner.style.fontFamily = clip.fontFamily;

      const mCaption = document.getElementById("modalCaption");
      applyTextStylesToElement(
        mCaption,
        clip.caption,
        clip.style,
        clip.fontFamily,
        clip.fontSize,
        clip.colorHex,
        clip.isCaps
      );

      const mBot = document.getElementById("modalBottom");
      if (clip.bgPercent === 0) {
        mBot.style.display = "none";
      } else {
        mBot.style.display = "block";
        mBot.style.height = clip.bgPercent + "%";
      }
      document.getElementById("modalBgBadge").textContent = clip.bg.name;

      const mVid = document.getElementById("modalTopVideo");
      const mYt = document.getElementById("modalTopYt");
      mVid.classList.add("hidden");
      mYt.classList.add("hidden");

      if (clip.source.type === "youtube" && clip.source.ytId) {
        mYt.src = `https://www.youtube.com/embed/${clip.source.ytId}?autoplay=1&mute=1&start=${clip.startSec}`;
        mYt.classList.remove("hidden");
      } else if ((clip.source.type === "file" || clip.source.type === "direct") && clip.source.url) {
        mVid.src = clip.source.url;
        mVid.currentTime = clip.startSec;
        mVid.classList.remove("hidden");
        mVid.play().catch(() => {});
      }

      document.getElementById("clipModal").classList.add("open");
    }

    document.getElementById("modalSaveTextBtn").addEventListener("click", () => {
      if (activeModalClipIndex < 0) return;
      const clip = readyClips[activeModalClipIndex];
      clip.banner = document.getElementById("modalEditBanner").value.trim() || clip.banner;
      clip.caption = document.getElementById("modalEditCaption").value.trim() || clip.caption;
      openClipModal(activeModalClipIndex);
      renderReadyList();
    });

    document.getElementById("modalCloseBtn").addEventListener("click", () => {
      document.getElementById("clipModal").classList.remove("open");
      document.getElementById("modalTopYt").src = "";
      document.getElementById("modalTopVideo").pause();
      activeModalClipIndex = -1;
    });

    // Экспорт выбранной нарезки в .webm
    document.getElementById("modalDownloadBtn").addEventListener("click", () => {
      if (activeModalClipIndex < 0) return;
      const clip = readyClips[activeModalClipIndex];
      const offCanvas = document.createElement("canvas");
      offCanvas.width = 540;
      offCanvas.height = 960;
      const octx = offCanvas.getContext("2d");

      const stream = offCanvas.captureStream(30);
      const recorder = new MediaRecorder(stream, { mimeType: "video/webm" });
      const chunks = [];
      recorder.ondataavailable = e => { if (e.data.size > 0) chunks.push(e.data); };
      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: "video/webm" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `lvzh-cut-part-${clip.partNum}.webm`;
        a.click();
      };

      const topVid = document.getElementById("modalTopVideo");
      let frameT = 0;
      recorder.start();
      const iv = setInterval(() => {
        frameT += 0.033;
        const botH = clip.bgPercent === 0 ? 0 : Math.round(960 * (clip.bgPercent / 100));
        const topH = 960 - botH;

        octx.fillStyle = "#11131a";
        octx.fillRect(0, 0, 540, topH);
        if (!topVid.classList.contains("hidden") && topVid.readyState >= 2) {
          octx.drawImage(topVid, 0, 0, 540, topH);
        }

        if (botH > 0) {
          octx.save();
          octx.beginPath();
          octx.rect(0, topH, 540, botH);
          octx.clip();
          octx.translate(0, topH);
          renderBackgroundScene(octx, 540, botH, clip.bg.id, frameT);
          octx.restore();
        }

        // Плашка сверху
        octx.fillStyle = "rgba(11, 12, 16, 0.88)";
        octx.fillRect(36, 36, 468, 52);
        octx.fillStyle = "#ffffff";
        octx.font = "bold 20px sans-serif";
        octx.textAlign = "center";
        octx.fillText(clip.banner.slice(0, 34), 270, 68);

        // Субтитры
        const txt = clip.isCaps ? clip.caption.toUpperCase() : clip.caption;
        octx.fillStyle = clip.colorHex;
        octx.font = "bold 26px sans-serif";
        octx.fillText(txt.slice(0, 30), 270, topH - 36);
      }, 33);

      setTimeout(() => {
        clearInterval(iv);
        if (recorder.state !== "inactive") recorder.stop();
      }, 4000);
    });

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
