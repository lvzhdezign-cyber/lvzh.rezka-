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
  <title>LVZH CUTS</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #0e1015;
      --panel: #151820;
      --panel-2: #1b1f29;
      --line: #262b38;
      --text: #e6e9ef;
      --muted: #8b92a2;
      --accent: #5b7cfa;
      --accent-bg: rgba(91, 124, 250, 0.14);
      --ok: #34c77b;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    body {
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      font-size: 13px;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    .topbar {
      background: var(--panel);
      border-bottom: 1px solid var(--line);
      padding: 12px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 24px;
      position: sticky;
      top: 0;
      z-index: 20;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .brand-mark {
      width: 30px;
      height: 30px;
      border-radius: 8px;
      background: var(--panel-2);
      border: 1px solid var(--line);
      display: grid;
      place-items: center;
    }

    .brand-title {
      font-size: 14px;
      font-weight: 600;
      letter-spacing: 0.3px;
    }

    .brand-sub {
      font-size: 11.5px;
      color: var(--muted);
    }

    .tabs {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .tab-btn {
      background: var(--panel-2);
      border: 1px solid var(--line);
      color: var(--muted);
      padding: 7px 16px;
      border-radius: 8px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      transition: background 0.18s ease, color 0.18s ease, border-color 0.18s ease;
    }

    .tab-btn:hover {
      color: var(--text);
      border-color: #363d50;
    }

    .tab-btn.active {
      background: var(--accent-bg);
      border-color: var(--accent);
      color: var(--text);
    }

    .layout {
      max-width: 1180px;
      margin: 0 auto;
      padding: 24px;
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      gap: 24px;
      align-items: start;
    }

    @media (max-width: 960px) {
      .layout {
        grid-template-columns: 1fr;
      }
    }

    .col-stack {
      display: flex;
      flex-direction: column;
      gap: 20px;
    }

    .card {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    .card-head {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    .card-title {
      font-size: 14px;
      font-weight: 600;
    }

    .card-desc {
      font-size: 12px;
      color: var(--muted);
    }

    .row-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
    }

    .row-3 {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 14px;
    }

    .row-4 {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 12px;
    }

    .field {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    label {
      font-size: 11.5px;
      color: var(--muted);
      font-weight: 500;
    }

    input[type="text"],
    input[type="number"],
    textarea,
    select {
      width: 100%;
      background: var(--bg);
      border: 1px solid var(--line);
      color: var(--text);
      padding: 9px 12px;
      border-radius: 8px;
      font-size: 12.5px;
      font-family: inherit;
      outline: none;
      transition: border-color 0.18s ease;
    }

    input:focus,
    textarea:focus,
    select:focus {
      border-color: var(--accent);
    }

    input[type="color"] {
      width: 100%;
      height: 36px;
      background: var(--bg);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 2px;
      cursor: pointer;
    }

    input[type="range"] {
      width: 100%;
      accent-color: var(--accent);
      cursor: pointer;
      margin-top: 4px;
    }

    .inline-input {
      display: flex;
      gap: 10px;
      align-items: center;
    }

    .btn {
      background: var(--panel-2);
      border: 1px solid var(--line);
      color: var(--text);
      padding: 9px 14px;
      border-radius: 8px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
      transition: background 0.18s ease, border-color 0.18s ease;
    }

    .btn:hover {
      background: #222734;
      border-color: #3a4257;
    }

    .btn-primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      font-weight: 600;
      padding: 11px 16px;
    }

    .btn-primary:hover {
      background: #4b6be8;
      border-color: #4b6be8;
    }

    .choice-tile {
      background: var(--bg);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px 8px;
      text-align: center;
      cursor: pointer;
      color: var(--muted);
      font-size: 11.5px;
      transition: border-color 0.18s ease, background 0.18s ease;
    }

    .choice-tile strong {
      display: block;
      font-size: 13px;
      color: var(--text);
      margin-bottom: 2px;
    }

    .choice-tile.active {
      background: var(--accent-bg);
      border-color: var(--accent);
      color: var(--text);
    }

    .pill-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .pill {
      background: var(--bg);
      border: 1px solid var(--line);
      color: var(--muted);
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 11.5px;
      cursor: pointer;
      transition: all 0.18s ease;
    }

    .pill.active {
      background: var(--accent-bg);
      border-color: var(--accent);
      color: var(--text);
    }

    .bg-list {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 10px;
    }

    .bg-item {
      background: var(--bg);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px 12px;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      gap: 2px;
      transition: border-color 0.18s ease, background 0.18s ease;
    }

    .bg-item.active {
      background: var(--accent-bg);
      border-color: var(--accent);
    }

    .bg-item span {
      font-size: 11px;
      color: var(--muted);
    }

    .check-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }

    .check-box {
      background: var(--bg);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 9px 12px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      font-size: 12px;
    }

    .check-box input[type="checkbox"] {
      width: 15px;
      height: 15px;
      accent-color: var(--accent);
      cursor: pointer;
      flex-shrink: 0;
    }

    .sticky-box {
      position: sticky;
      top: 76px;
    }

    .preview-frame-wrap {
      display: flex;
      justify-content: center;
      padding: 4px 0;
    }

    .preview-frame {
      width: 270px;
      height: 480px;
      border-radius: 18px;
      overflow: hidden;
      border: 1px solid #2d3344;
      background: #090b0f;
    }

    .preview-frame canvas {
      width: 100%;
      height: 100%;
      display: block;
    }

    .status-line {
      background: var(--bg);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px 12px;
      font-size: 12px;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
    }

    .status-line strong {
      color: var(--text);
      font-weight: 500;
    }

    .ready-card {
      background: var(--bg);
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 14px 16px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
    }

    .ready-info {
      display: flex;
      flex-direction: column;
      gap: 3px;
    }

    .ready-title {
      font-size: 13px;
      font-weight: 600;
    }

    .ready-sub {
      font-size: 11.5px;
      color: var(--muted);
    }

    .ready-actions {
      display: flex;
      gap: 8px;
    }

    .modal-bg {
      position: fixed;
      inset: 0;
      background: rgba(6, 8, 12, 0.78);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 20px;
      z-index: 50;
    }

    .modal-bg.open {
      display: flex;
    }

    .modal-box {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 22px;
      width: 100%;
      max-width: 680px;
      display: grid;
      grid-template-columns: 260px 1fr;
      gap: 22px;
      align-items: start;
    }

    @media (max-width: 720px) {
      .modal-box {
        grid-template-columns: 1fr;
      }
    }

    .toast-msg {
      position: fixed;
      bottom: 20px;
      right: 20px;
      background: var(--panel-2);
      border: 1px solid var(--ok);
      color: var(--text);
      padding: 10px 16px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: 500;
      z-index: 80;
      opacity: 0;
      transform: translateY(8px);
      transition: opacity 0.2s ease, transform 0.2s ease;
      pointer-events: none;
    }

    .toast-msg.show {
      opacity: 1;
      transform: translateY(0);
    }

    .hidden {
      display: none !important;
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <div class="brand-mark" aria-hidden="true">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
          <rect x="4" y="4" width="7" height="16" rx="1.5" stroke="#e6e9ef" stroke-width="1.8"/>
          <rect x="13" y="4" width="7" height="16" rx="1.5" stroke="#5b7cfa" stroke-width="1.8"/>
        </svg>
      </div>
      <div>
        <div class="brand-title">LVZH CUTS</div>
        <div class="brand-sub">Минималистичная студия нарезок</div>
      </div>
    </div>

    <nav class="tabs">
      <button class="tab-btn active" data-tab="studio">Нарезка</button>
      <button class="tab-btn" data-tab="ready">Готовые (<span id="readyTabCount">0</span>)</button>
      <button class="tab-btn" data-tab="profile">Профиль</button>
    </nav>
  </header>

  <main id="tab-studio" class="layout">
    <div class="col-stack">
      <!-- Источник и нарезка -->
      <section class="card">
        <div class="card-head">
          <div class="card-title">Источник и интервалы</div>
          <div class="card-desc">Вставь ссылку на видео или загрузи файл, затем задай отрезки для нарезки</div>
        </div>

        <div class="row-2">
          <button class="choice-tile active" id="srcLinkBtn" type="button"><strong>Ссылка</strong>Источник по URL</button>
          <button class="choice-tile" id="srcFileBtn" type="button"><strong>Файл</strong>Видео с компьютера</button>
        </div>

        <div id="srcLinkBox" class="field">
          <label for="urlInput">Ссылка на видео</label>
          <div class="inline-input">
            <input type="text" id="urlInput" placeholder="https://youtu.be/... или прямая ссылка на видео" />
            <button class="btn" id="connectUrlBtn" type="button">Подключить</button>
          </div>
        </div>

        <div id="srcFileBox" class="field hidden">
          <label for="fileInput">Выбрать видеофайл</label>
          <input type="file" id="fileInput" accept="video/*" />
        </div>

        <div class="status-line" id="sourceStatusBar">
          <span>Источник:</span>
          <strong id="sourceStatusVal">Не выбран</strong>
        </div>

        <div class="row-4">
          <div class="field">
            <label for="startSecInput">Старт (сек)</label>
            <input type="number" id="startSecInput" min="0" value="0" />
          </div>
          <div class="field">
            <label for="durSecInput">Длина (сек)</label>
            <input type="number" id="durSecInput" min="5" max="120" value="30" />
          </div>
          <div class="field">
            <label for="countInput">Частей</label>
            <input type="number" id="countInput" min="1" max="15" value="3" />
          </div>
          <div class="field">
            <label for="stepSecInput">Шаг (сек)</label>
            <input type="number" id="stepSecInput" min="0" max="120" value="5" />
          </div>
        </div>

        <div class="row-2">
          <button class="btn" id="addOneClipBtn" type="button">+ Добавить ролик в «Готовые»</button>
          <button class="btn btn-primary" id="runBatchBtn" type="button">Нарезать все части</button>
        </div>
      </section>

      <!-- Качество и плавность -->
      <section class="card">
        <div class="card-head">
          <div class="card-title">Качество и плавность</div>
          <div class="card-desc">Разрешение и частота кадров без лишней нагрузки</div>
        </div>

        <div class="row-3">
          <div class="field">
            <label for="qualitySelect">Качество</label>
            <select id="qualitySelect">
              <option value="480">480p</option>
              <option value="720" selected>720p</option>
              <option value="1080">1080p</option>
            </select>
          </div>
          <div class="field">
            <label for="fpsSelect">Кадры (FPS)</label>
            <select id="fpsSelect">
              <option value="24">24 FPS</option>
              <option value="30" selected>30 FPS</option>
              <option value="60">60 FPS</option>
            </select>
          </div>
          <div class="field">
            <label for="smoothSelect">Плавность</label>
            <select id="smoothSelect">
              <option value="soft">Мягкая</option>
              <option value="smooth" selected>Плавная</option>
              <option value="exact">Точная</option>
            </select>
          </div>
        </div>
      </section>

      <!-- Нижний фон и кадр -->
      <section class="card">
        <div class="card-head">
          <div class="card-title">Нижний фон и пропорции</div>
          <div class="card-desc">Доля экрана снизу, спокойный фон или свой видеофайл</div>
        </div>

        <div class="row-4" id="ratioGroup">
          <div class="choice-tile active" data-ratio="50"><strong>50%</strong>Половина</div>
          <div class="choice-tile" data-ratio="60"><strong>60%</strong>Ниже</div>
          <div class="choice-tile" data-ratio="70"><strong>70%</strong>Больше низ</div>
          <div class="choice-tile" data-ratio="0"><strong>0%</strong>Целиком</div>
        </div>

        <div class="pill-row" id="bgFilterGroup">
          <button class="pill active" data-cat="all" type="button">Все</button>
          <button class="pill" data-cat="subway" type="button">Subway</button>
          <button class="pill" data-cat="gta" type="button">GTA</button>
          <button class="pill" data-cat="minecraft" type="button">Minecraft</button>
          <button class="pill" data-cat="parkour" type="button">Паркур</button>
          <button class="pill" data-cat="custom" type="button">Свой файл</button>
        </div>

        <div class="bg-list" id="bgList"></div>

        <div id="customBgBox" class="field hidden">
          <label for="customBgInput">Видеофайл для нижнего фона</label>
          <input type="file" id="customBgInput" accept="video/*" />
        </div>

        <div class="row-2">
          <div class="field">
            <label>Масштаб верхнего кадра: <span id="zoomLabel">100%</span></label>
            <input type="range" id="zoomRange" min="100" max="150" value="100" />
          </div>
          <div class="field">
            <label>Скорость фона: <span id="speedLabel">1.0x</span></label>
            <input type="range" id="speedRange" min="0.5" max="2.0" step="0.1" value="1.0" />
          </div>
        </div>

        <div class="check-row">
          <div class="check-box"><span>Зеркалить верх</span><input type="checkbox" id="mirrorCheck" /></div>
          <div class="check-box"><span>Линия разделения</span><input type="checkbox" id="dividerCheck" checked /></div>
        </div>
      </section>

      <!-- Текст и звук -->
      <section class="card">
        <div class="card-head">
          <div class="card-title">Текст и звук</div>
          <div class="card-desc">Свой заголовок, текст субтитров, шрифт и выбор звукового сопровождения</div>
        </div>

        <div class="field">
          <label for="titleInput">Заголовок сверху</label>
          <input type="text" id="titleInput" value="Короткий момент" />
        </div>

        <div class="field">
          <label for="subInput">Текст субтитров</label>
          <textarea id="subInput" rows="2">Напиши свой текст здесь</textarea>
        </div>

        <div class="row-3">
          <div class="field">
            <label for="fontSelect">Шрифт</label>
            <select id="fontSelect">
              <option value="Inter, sans-serif" selected>Inter (Аккуратный)</option>
              <option value="system-ui, sans-serif">System UI</option>
              <option value="Arial, sans-serif">Arial</option>
              <option value="monospace">Monospace</option>
            </select>
          </div>
          <div class="field">
            <label for="subSizeSelect">Размер текста</label>
            <select id="subSizeSelect">
              <option value="13">Малый</option>
              <option value="15" selected>Средний</option>
              <option value="18">Крупный</option>
            </select>
          </div>
          <div class="field">
            <label for="subColorInput">Цвет текста</label>
            <input type="color" id="subColorInput" value="#e6e9ef" />
          </div>
        </div>

        <div class="row-2">
          <div class="field">
            <label for="soundSelect">Звук</label>
            <select id="soundSelect">
              <option value="soft" selected>Тихий фон</option>
              <option value="click">Мягкий клик</option>
              <option value="chime">Лёгкий сигнал</option>
              <option value="mute">Без звука</option>
            </select>
          </div>
          <div class="field">
            <label>Громкость звука: <span id="volLabel">35%</span></label>
            <input type="range" id="volRange" min="0" max="100" value="35" />
          </div>
        </div>

        <div class="check-row">
          <div class="check-box"><span>Плашка под текстом</span><input type="checkbox" id="subBoxCheck" checked /></div>
          <div class="check-box"><span>Проверка звука</span><button class="btn" id="testAudioBtn" type="button">Звук</button></div>
        </div>
      </section>
    </div>

    <!-- Правая колонка: аккуратный предпросмотр -->
    <div class="col-stack sticky-box">
      <section class="card">
        <div class="card-head">
          <div class="card-title">Предпросмотр</div>
          <div class="card-desc" id="previewMeta">720p · 30 FPS · Фон 50%</div>
        </div>

        <div class="preview-frame-wrap">
          <div class="preview-frame">
            <canvas id="mainCanvas" width="270" height="480"></canvas>
          </div>
        </div>

        <div class="row-2">
          <button class="btn" id="playPauseBtn" type="button">Пауза</button>
          <button class="btn" id="openReadyQuickBtn" type="button">Открыть «Готовые»</button>
        </div>

        <div class="status-line">
          <span>Готовых роликов:</span>
          <strong id="readySummaryCount">0</strong>
        </div>
      </section>
    </div>
  </main>

  <section id="tab-ready" class="layout hidden" style="grid-template-columns: 1fr;">
    <div class="card">
      <div class="card-head">
        <div class="card-title">Готовые ролики</div>
        <div class="card-desc">Нажми «Открыть», чтобы посмотреть часть, поправить текст или скачать .webm</div>
      </div>
      <div id="readyContainer" class="col-stack" style="gap: 12px;">
        <div class="card-desc">Пока роликов нет. Нажми «+ Добавить ролик в «Готовые»» или «Нарезать все части».</div>
      </div>
    </div>
  </section>

  <section id="tab-profile" class="layout hidden" style="grid-template-columns: 1fr;">
    <div class="card">
      <div class="card-head">
        <div class="card-title">Профиль</div>
        <div class="card-desc">LVZH CUTS · Локальное рабочее окно</div>
      </div>
      <div class="status-line">
        <span>Текущие параметры:</span>
        <strong id="profileParams">720p · 30 FPS</strong>
      </div>
    </div>
  </section>

  <!-- Модальное окно готового ролика -->
  <div class="modal-bg" id="readyModal">
    <div class="modal-box">
      <div class="preview-frame-wrap">
        <div class="preview-frame" style="width: 240px; height: 426px;">
          <canvas id="modalCanvas" width="240" height="426"></canvas>
        </div>
      </div>
      <div class="col-stack" style="gap: 14px;">
        <div class="card-head">
          <div class="card-title" id="modalTitle">Ролик</div>
          <div class="card-desc" id="modalRange">00:00 – 00:30</div>
        </div>
        <div class="field">
          <label for="modalTitleInput">Заголовок ролика</label>
          <input type="text" id="modalTitleInput" />
        </div>
        <div class="field">
          <label for="modalSubInput">Текст субтитров</label>
          <textarea id="modalSubInput" rows="2"></textarea>
        </div>
        <div class="row-2">
          <button class="btn" id="modalSaveBtn" type="button">Сохранить</button>
          <button class="btn btn-primary" id="modalDownloadBtn" type="button">Скачать .webm</button>
        </div>
        <button class="btn" id="modalCloseBtn" type="button">Закрыть</button>
      </div>
    </div>
  </div>

  <div class="toast-msg" id="toast"></div>

  <script>
    const BACKGROUNDS = [
      { id: "sw", name: "Subway Surfers", cat: "subway", sub: "Пути и движение" },
      { id: "gta", name: "GTA Трек", cat: "gta", sub: "Ночная дорога" },
      { id: "mc", name: "Minecraft Блоки", cat: "minecraft", sub: "Платформы в воздухе" },
      { id: "pk", name: "Паркур Крыши", cat: "parkour", sub: "Городской ритм" },
      { id: "custom", name: "Свой файл", cat: "custom", sub: "Видео с диска" }
    ];

    const state = {
      playing: true,
      sourceType: "link",
      sourceName: "Не выбран",
      sourceFileUrl: "",
      bgRatio: 50,
      bgCat: "all",
      selectedBg: BACKGROUNDS[0],
      customBgUrl: "",
      quality: 720,
      fps: 30,
      smooth: "smooth",
      zoom: 1.0,
      bgSpeed: 1.0,
      mirror: false,
      divider: true,
      banner: "Короткий момент",
      caption: "Напиши свой текст здесь",
      font: "Inter, sans-serif",
      subSize: 15,
      subColor: "#e6e9ef",
      subBox: true,
      sound: "soft",
      vol: 0.35,
      clips: [],
      modalIdx: -1,
      time: 0
    };

    const srcVideo = document.createElement("video");
    srcVideo.muted = true;
    srcVideo.loop = true;
    srcVideo.playsInline = true;

    const bgVideo = document.createElement("video");
    bgVideo.muted = true;
    bgVideo.loop = true;
    bgVideo.playsInline = true;

    let actx = null;
    function playSound(kind) {
      const mode = kind || state.sound;
      if (mode === "mute" || state.vol <= 0.01) return;
      if (!actx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (AC) actx = new AC();
      }
      if (!actx) return;
      if (actx.state === "suspended") actx.resume().catch(() => {});

      const osc = actx.createOscillator();
      const gain = actx.createGain();
      const t = actx.currentTime;

      if (mode === "click") {
        osc.type = "triangle";
        osc.frequency.setValueAtTime(520, t);
        osc.frequency.exponentialRampToValueAtTime(240, t + 0.06);
      } else if (mode === "chime") {
        osc.type = "sine";
        osc.frequency.setValueAtTime(660, t);
        osc.frequency.exponentialRampToValueAtTime(880, t + 0.12);
      } else {
        osc.type = "sine";
        osc.frequency.setValueAtTime(300, t);
        osc.frequency.exponentialRampToValueAtTime(420, t + 0.09);
      }

      gain.gain.setValueAtTime(state.vol * 0.16, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 0.13);
      osc.connect(gain);
      gain.connect(actx.destination);
      osc.start(t);
      osc.stop(t + 0.14);
    }

    function showToast(text) {
      const el = document.getElementById("toast");
      el.textContent = text;
      el.classList.add("show");
      clearTimeout(el._t);
      el._t = setTimeout(() => el.classList.remove("show"), 2200);
    }

    function switchTab(tabName) {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === tabName));
      document.getElementById("tab-studio").classList.toggle("hidden", tabName !== "studio");
      document.getElementById("tab-ready").classList.toggle("hidden", tabName !== "ready");
      document.getElementById("tab-profile").classList.toggle("hidden", tabName !== "profile");
    }

    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    document.getElementById("openReadyQuickBtn").addEventListener("click", () => switchTab("ready"));

    // Источник
    document.getElementById("srcLinkBtn").addEventListener("click", () => {
      state.sourceType = "link";
      document.getElementById("srcLinkBtn").classList.add("active");
      document.getElementById("srcFileBtn").classList.remove("active");
      document.getElementById("srcLinkBox").classList.remove("hidden");
      document.getElementById("srcFileBox").classList.add("hidden");
    });

    document.getElementById("srcFileBtn").addEventListener("click", () => {
      state.sourceType = "file";
      document.getElementById("srcFileBtn").classList.add("active");
      document.getElementById("srcLinkBtn").classList.remove("active");
      document.getElementById("srcFileBox").classList.remove("hidden");
      document.getElementById("srcLinkBox").classList.add("hidden");
    });

    document.getElementById("connectUrlBtn").addEventListener("click", () => {
      const val = document.getElementById("urlInput").value.trim();
      if (!val) return;
      state.sourceName = val;
      state.sourceFileUrl = "";
      document.getElementById("sourceStatusVal").textContent = val;
      playSound("click");
      showToast("Ссылка подключена");
    });

    document.getElementById("fileInput").addEventListener("change", e => {
      const f = e.target.files[0];
      if (!f) return;
      const u = URL.createObjectURL(f);
      state.sourceName = f.name;
      state.sourceFileUrl = u;
      srcVideo.src = u;
      srcVideo.play().catch(() => {});
      document.getElementById("sourceStatusVal").textContent = f.name;
      playSound("click");
      showToast("Видеофайл загружен");
    });

    document.getElementById("customBgInput").addEventListener("change", e => {
      const f = e.target.files[0];
      if (!f) return;
      const u = URL.createObjectURL(f);
      state.customBgUrl = u;
      bgVideo.src = u;
      bgVideo.play().catch(() => {});
      state.selectedBg = { id: "custom", name: f.name, cat: "custom", sub: "Свой файл" };
      renderBgList();
      updateMeta();
    });

    // Пропорции фона
    document.querySelectorAll("#ratioGroup .choice-tile").forEach(tile => {
      tile.addEventListener("click", () => {
        document.querySelectorAll("#ratioGroup .choice-tile").forEach(t => t.classList.remove("active"));
        tile.classList.add("active");
        state.bgRatio = Number(tile.dataset.ratio);
        updateMeta();
      });
    });

    // Фильтр фонов
    document.querySelectorAll("#bgFilterGroup .pill").forEach(p => {
      p.addEventListener("click", () => {
        document.querySelectorAll("#bgFilterGroup .pill").forEach(x => x.classList.remove("active"));
        p.classList.add("active");
        state.bgCat = p.dataset.cat;
        renderBgList();
      });
    });

    function renderBgList() {
      const wrap = document.getElementById("bgList");
      wrap.innerHTML = "";
      const items = state.bgCat === "all"
        ? BACKGROUNDS
        : BACKGROUNDS.filter(b => b.cat === state.bgCat);

      items.forEach(item => {
        const div = document.createElement("div");
        div.className = "bg-item" + (state.selectedBg.id === item.id ? " active" : "");
        div.innerHTML = `<strong>${item.name}</strong><span>${item.sub}</span>`;
        div.addEventListener("click", () => {
          state.selectedBg = item;
          document.getElementById("customBgBox").classList.toggle("hidden", item.cat !== "custom");
          renderBgList();
          updateMeta();
        });
        wrap.appendChild(div);
      });
    }

    function updateMeta() {
      document.getElementById("previewMeta").textContent =
        `${state.quality}p · ${state.fps} FPS · Фон ${state.bgRatio}%`;
      document.getElementById("profileParams").textContent =
        `${state.quality}p · ${state.fps} FPS · ${state.smooth}`;
    }

    function bindInputs() {
      document.getElementById("qualitySelect").addEventListener("change", e => {
        state.quality = Number(e.target.value);
        updateMeta();
      });
      document.getElementById("fpsSelect").addEventListener("change", e => {
        state.fps = Number(e.target.value);
        updateMeta();
      });
      document.getElementById("smoothSelect").addEventListener("change", e => {
        state.smooth = e.target.value;
        updateMeta();
      });
      document.getElementById("zoomRange").addEventListener("input", e => {
        state.zoom = Number(e.target.value) / 100;
        document.getElementById("zoomLabel").textContent = e.target.value + "%";
      });
      document.getElementById("speedRange").addEventListener("input", e => {
        state.bgSpeed = Number(e.target.value);
        document.getElementById("speedLabel").textContent = Number(e.target.value).toFixed(1) + "x";
      });
      document.getElementById("mirrorCheck").addEventListener("change", e => state.mirror = e.target.checked);
      document.getElementById("dividerCheck").addEventListener("change", e => state.divider = e.target.checked);
      document.getElementById("titleInput").addEventListener("input", e => state.banner = e.target.value);
      document.getElementById("subInput").addEventListener("input", e => state.caption = e.target.value);
      document.getElementById("fontSelect").addEventListener("change", e => state.font = e.target.value);
      document.getElementById("subSizeSelect").addEventListener("change", e => state.subSize = Number(e.target.value));
      document.getElementById("subColorInput").addEventListener("input", e => state.subColor = e.target.value);
      document.getElementById("subBoxCheck").addEventListener("change", e => state.subBox = e.target.checked);
      document.getElementById("soundSelect").addEventListener("change", e => state.sound = e.target.value);
      document.getElementById("volRange").addEventListener("input", e => {
        state.vol = Number(e.target.value) / 100;
        document.getElementById("volLabel").textContent = e.target.value + "%";
      });
      document.getElementById("testAudioBtn").addEventListener("click", () => playSound());
      document.getElementById("playPauseBtn").addEventListener("click", () => {
        state.playing = !state.playing;
        document.getElementById("playPauseBtn").textContent = state.playing ? "Пауза" : "Пуск";
      });
    }

    // Аккуратный перенос текста по строкам
    function wrapLines(ctx, text, maxWidth) {
      const words = (text || "").trim().split(/\s+/).filter(Boolean);
      if (!words.length) return [];
      const lines = [];
      let line = words[0];
      for (let i = 1; i < words.length; i++) {
        const test = line + " " + words[i];
        if (ctx.measureText(test).width <= maxWidth) {
          line = test;
        } else {
          lines.push(line);
          line = words[i];
        }
      }
      lines.push(line);
      return lines.slice(0, 3);
    }

    function drawFrame(ctx, w, h, t, cfg) {
      const c = cfg || state;
      const s = w / 270;
      const botH = c.bgRatio === 0 ? 0 : Math.round(h * (c.bgRatio / 100));
      const topH = h - botH;

      // Верхний блок
      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, w, topH);
      ctx.clip();

      ctx.fillStyle = "#12151d";
      ctx.fillRect(0, 0, w, topH);

      if (c.sourceFileUrl && srcVideo.readyState >= 2) {
        const vw = srcVideo.videoWidth || 16;
        const vh = srcVideo.videoHeight || 9;
        const sc = Math.max(w / vw, topH / vh) * c.zoom;
        const dw = vw * sc;
        const dh = vh * sc;
        ctx.save();
        if (c.mirror) {
          ctx.translate(w, 0);
          ctx.scale(-1, 1);
        }
        ctx.drawImage(srcVideo, (w - dw) / 2, (topH - dh) / 2, dw, dh);
        ctx.restore();
      } else {
        ctx.fillStyle = "#171b24";
        ctx.fillRect(0, 0, w, topH);
        ctx.fillStyle = "#7c8496";
        ctx.font = `500 ${Math.round(11 * s)}px ${c.font}`;
        ctx.textAlign = "center";
        ctx.fillText(c.sourceName === "Не выбран" ? "Видеослой" : c.sourceName.slice(0, 28), w / 2, topH * 0.45);
      }

      // Заголовок сверху
      if ((c.banner || "").trim()) {
        const pad = 12 * s;
        const bh = 26 * s;
        ctx.fillStyle = "rgba(14, 16, 21, 0.84)";
        ctx.beginPath();
        ctx.roundRect(pad, 12 * s, w - pad * 2, bh, 6 * s);
        ctx.fill();
        ctx.fillStyle = "#e6e9ef";
        ctx.font = `600 ${Math.round(11 * s)}px ${c.font}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(c.banner.trim().slice(0, 32), w / 2, 12 * s + bh / 2);
      }

      // Субтитры с аккуратным переносом
      if ((c.caption || "").trim()) {
        const fs = Math.round(c.subSize * s * 0.85);
        ctx.font = `600 ${fs}px ${c.font}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        const lines = wrapLines(ctx, c.caption, w - 36 * s);
        const lineH = fs * 1.3;
        const totalH = lines.length * lineH;
        const cy = topH * 0.68;

        if (c.subBox) {
          ctx.fillStyle = "rgba(14, 16, 21, 0.82)";
          ctx.beginPath();
          ctx.roundRect(14 * s, cy - totalH / 2 - 6 * s, w - 28 * s, totalH + 12 * s, 7 * s);
          ctx.fill();
        }

        ctx.fillStyle = c.subColor;
        lines.forEach((ln, idx) => {
          const ly = cy - totalH / 2 + (idx + 0.5) * lineH;
          ctx.fillText(ln, w / 2, ly);
        });
      }
      ctx.restore();

      // Нижний фон
      if (botH > 0) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(0, topH, w, botH);
        ctx.clip();

        if (c.selectedBg.cat === "custom" && c.customBgUrl && bgVideo.readyState >= 2) {
          ctx.drawImage(bgVideo, 0, topH, w, botH);
        } else {
          ctx.translate(0, topH);
          drawMinimalBg(ctx, w, botH, c.selectedBg.id, t * c.bgSpeed);
          ctx.translate(0, -topH);
        }

        if (c.divider) {
          ctx.fillStyle = "#3a4257";
          ctx.fillRect(0, topH, w, 1);
        }
        ctx.restore();
      }
    }

    function drawMinimalBg(ctx, w, h, id, t) {
      ctx.fillStyle = "#10131a";
      ctx.fillRect(0, 0, w, h);

      ctx.strokeStyle = "rgba(230, 233, 239, 0.08)";
      ctx.lineWidth = 1;
      const step = 22;
      const offset = (t * 48) % step;
      for (let y = offset; y < h; y += step) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }

      const cx = w / 2 + Math.sin(t * 1.6) * (w * 0.22);
      const cy = h * 0.62 - Math.abs(Math.sin(t * 3.2)) * (h * 0.14);
      ctx.fillStyle = id === "gta" ? "#7c8ba1" : "#5b7cfa";
      ctx.beginPath();
      ctx.arc(cx, cy, 8, 0, Math.PI * 2);
      ctx.fill();
    }

    const mainCanvas = document.getElementById("mainCanvas");
    const mainCtx = mainCanvas.getContext("2d");
    const modalCanvas = document.getElementById("modalCanvas");
    const modalCtx = modalCanvas.getContext("2d");

    let lastTs = performance.now();
    function render(now) {
      const dt = Math.min((now - lastTs) / 1000, 0.05);
      lastTs = now;
      const mult = state.smooth === "soft" ? 0.75 : state.smooth === "exact" ? 1.0 : 0.9;
      if (state.playing) state.time += dt * mult;

      drawFrame(mainCtx, mainCanvas.width, mainCanvas.height, state.time, null);

      if (document.getElementById("readyModal").classList.contains("open") && state.modalIdx >= 0) {
        drawFrame(modalCtx, modalCanvas.width, modalCanvas.height, state.time, state.clips[state.modalIdx]);
      }
      requestAnimationFrame(render);
    }
    requestAnimationFrame(render);

    function fmtTime(sec) {
      const m = Math.floor(sec / 60);
      const s = Math.floor(sec % 60);
      return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    }

    function pushClips(count) {
      const start = Math.max(0, Number(document.getElementById("startSecInput").value || 0));
      const dur = Math.max(5, Number(document.getElementById("durSecInput").value || 30));
      const step = Math.max(0, Number(document.getElementById("stepSecInput").value || 0));
      const baseTitle = (document.getElementById("titleInput").value || "Ролик").trim();

      const added = [];
      for (let i = 0; i < count; i++) {
        const sSec = start + i * (dur + step);
        const eSec = sSec + dur;
        added.push({
          id: Date.now() + i + Math.random(),
          title: count > 1 ? `${baseTitle} · ${i + 1}` : baseTitle,
          banner: baseTitle,
          caption: state.caption,
          startSec: sSec,
          endSec: eSec,
          bgRatio: state.bgRatio,
          selectedBg: { ...state.selectedBg },
          customBgUrl: state.customBgUrl,
          sourceName: state.sourceName,
          sourceFileUrl: state.sourceFileUrl,
          zoom: state.zoom,
          bgSpeed: state.bgSpeed,
          mirror: state.mirror,
          divider: state.divider,
          font: state.font,
          subSize: state.subSize,
          subColor: state.subColor,
          subBox: state.subBox
        });
      }

      state.clips = added.concat(state.clips);
      renderReadyList();
      playSound("chime");
      showToast(`Добавлено в «Готовые»: ${added.length}`);
    }

    document.getElementById("addOneClipBtn").addEventListener("click", () => pushClips(1));
    document.getElementById("runBatchBtn").addEventListener("click", () => {
      const n = Math.max(1, Math.min(15, Number(document.getElementById("countInput").value || 3)));
      pushClips(n);
    });

    function renderReadyList() {
      document.getElementById("readyTabCount").textContent = state.clips.length;
      document.getElementById("readySummaryCount").textContent = state.clips.length;
      const box = document.getElementById("readyContainer");

      if (!state.clips.length) {
        box.innerHTML = `<div class="card-desc">Пока роликов нет. Нажми «+ Добавить ролик в «Готовые»» или «Нарезать все части».</div>`;
        return;
      }

      box.innerHTML = "";
      state.clips.forEach((clip, idx) => {
        const row = document.createElement("div");
        row.className = "ready-card";
        row.innerHTML = `
          <div class="ready-info">
            <div class="ready-title">${clip.title}</div>
            <div class="ready-sub">${fmtTime(clip.startSec)} – ${fmtTime(clip.endSec)} · ${clip.selectedBg.name} (${clip.bgRatio}%)</div>
          </div>
          <div class="ready-actions">
            <button class="btn open-btn" type="button">Открыть</button>
            <button class="btn del-btn" type="button">Удалить</button>
          </div>
        `;
        row.querySelector(".open-btn").addEventListener("click", () => openModal(idx));
        row.querySelector(".del-btn").addEventListener("click", () => {
          state.clips.splice(idx, 1);
          renderReadyList();
        });
        box.appendChild(row);
      });
    }

    function openModal(idx) {
      state.modalIdx = idx;
      const clip = state.clips[idx];
      document.getElementById("modalTitle").textContent = clip.title;
      document.getElementById("modalRange").textContent = `${fmtTime(clip.startSec)} – ${fmtTime(clip.endSec)}`;
      document.getElementById("modalTitleInput").value = clip.banner;
      document.getElementById("modalSubInput").value = clip.caption;
      document.getElementById("readyModal").classList.add("open");
    }

    document.getElementById("modalSaveBtn").addEventListener("click", () => {
      if (state.modalIdx < 0) return;
      const clip = state.clips[state.modalIdx];
      clip.banner = document.getElementById("modalTitleInput").value.trim() || clip.banner;
      clip.title = clip.banner;
      clip.caption = document.getElementById("modalSubInput").value.trim() || clip.caption;
      document.getElementById("modalTitle").textContent = clip.title;
      renderReadyList();
      showToast("Сохранено");
    });

    document.getElementById("modalCloseBtn").addEventListener("click", () => {
      document.getElementById("readyModal").classList.remove("open");
      state.modalIdx = -1;
    });

    document.getElementById("modalDownloadBtn").addEventListener("click", () => {
      if (state.modalIdx < 0) return;
      const clip = state.clips[state.modalIdx];
      const h = state.quality;
      const w = Math.round((h * 9) / 16);
      const off = document.createElement("canvas");
      off.width = w;
      off.height = h;
      const octx = off.getContext("2d");

      const stream = off.captureStream(state.fps);
      const rec = new MediaRecorder(stream, { mimeType: "video/webm" });
      const chunks = [];
      rec.ondataavailable = e => { if (e.data.size > 0) chunks.push(e.data); };
      rec.onstop = () => {
        const blob = new Blob(chunks, { type: "video/webm" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `lvzh-cut-${h}p.webm`;
        a.click();
        showToast("Файл скачан");
      };

      let t = 0;
      const interval = Math.round(1000 / state.fps);
      rec.start();
      const timer = setInterval(() => {
        t += 1 / state.fps;
        drawFrame(octx, w, h, t, clip);
      }, interval);

      setTimeout(() => {
        clearInterval(timer);
        if (rec.state !== "inactive") rec.stop();
      }, 2500);
    });

    renderBgList();
    bindInputs();
    updateMeta();
  </script>
</body>
</html>
"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_server(directory):
    os.chdir(directory)
    server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, port


def find_browser():
    paths = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


def main():
    temp_dir = tempfile.mkdtemp(prefix="lvzh_cuts_")
    html_path = os.path.join(temp_dir, "index.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(HTML_CONTENT)

    server, port = start_server(temp_dir)
    url = f"http://127.0.0.1:{port}/index.html"

    try:
        import webview
        webview.create_window(
            "LVZH CUTS",
            url,
            width=1220,
            height=800,
            min_size=(920, 660),
            background_color="#0e1015",
        )
        webview.start()
        server.shutdown()
        return
    except Exception:
        pass

    browser = find_browser()
    profile_dir = tempfile.mkdtemp(prefix="lvzh_profile_")
    if browser:
        proc = subprocess.Popen([
            browser,
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1220,800",
        ])
        try:
            while proc.poll() is None:
                time.sleep(0.4)
        finally:
            server.shutdown()
    else:
        import tkinter as tk
        root = tk.Tk()
        root.title("LVZH CUTS")
        root.geometry("380x140")
        root.configure(bg="#0e1015")
        tk.Label(root, text="LVZH CUTS запущен", fg="#e6e9ef", bg="#0e1015", font=("Segoe UI", 12, "bold")).pack(pady=18)
        tk.Label(root, text=url, fg="#8b92a2", bg="#0e1015", font=("Segoe UI", 9)).pack()
        root.mainloop()
        server.shutdown()


if __name__ == "__main__":
    main()
