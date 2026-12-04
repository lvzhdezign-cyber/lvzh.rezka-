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
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Montserrat:wght@600;700;800&family=Oswald:wght@600;700&family=Roboto+Mono:wght@500;700&family=Unbounded:wght@700;800&display=swap" rel="stylesheet">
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
      line-height: 1.4;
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
      max-width: 1260px;
      margin: 0 auto;
      padding: 18px;
      display: grid;
      grid-template-columns: 1.2fr 0.8fr;
      gap: 18px;
    }

    @media (max-width: 1000px) {
      .container {
        grid-template-columns: 1fr;
      }
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px;
      margin-bottom: 14px;
    }

    .card-title {
      font-size: 15px;
      font-weight: 700;
      margin-bottom: 3px;
    }

    .card-sub {
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 12px;
    }

    .seg-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-bottom: 12px;
    }

    .seg-btn {
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--muted);
      padding: 8px 12px;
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
      margin-bottom: 5px;
    }

    input[type="text"],
    input[type="number"],
    textarea,
    select {
      width: 100%;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 8px 10px;
      border-radius: 8px;
      font-size: 12.5px;
      font-family: inherit;
      outline: none;
    }

    input:focus, textarea:focus, select:focus {
      border-color: var(--accent);
    }

    input[type="color"] {
      width: 100%;
      height: 34px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 2px;
      cursor: pointer;
    }

    input[type="range"] {
      width: 100%;
      accent-color: var(--accent);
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
      padding: 8px 12px;
      border-radius: 8px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
    }

    .btn:hover {
      border-color: #3e465c;
    }

    .btn-primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      width: 100%;
      padding: 11px;
      font-weight: 700;
      font-size: 13px;
      margin-top: 8px;
    }

    .source-card-box {
      margin-top: 10px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 12px;
      display: none;
    }

    .source-card-box.visible {
      display: block;
    }

    .grid-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-bottom: 10px;
    }

    .grid-3 {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
      margin-bottom: 10px;
    }

    .grid-4 {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-bottom: 10px;
    }

    .ratio-item {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 8px 6px;
      text-align: center;
      cursor: pointer;
      font-size: 11.5px;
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
      margin-bottom: 8px;
    }

    .pill {
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--muted);
      font-size: 11.5px;
      padding: 4px 10px;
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
      padding: 9px;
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

    .toggle-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-top: 8px;
    }

    .toggle-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 10px;
      font-size: 12px;
    }

    .sticky-col {
      position: sticky;
      top: 72px;
    }

    .phone-wrap {
      display: flex;
      justify-content: center;
      margin-bottom: 12px;
    }

    .phone {
      width: 280px;
      height: 498px;
      background: #050608;
      border: 2px solid #2b3040;
      border-radius: 24px;
      overflow: hidden;
      position: relative;
    }

    .phone canvas {
      width: 100%;
      height: 100%;
      display: block;
    }

    .progress-box {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 11px;
    }

    .progress-head {
      display: flex;
      justify-content: space-between;
      font-size: 12.5px;
      font-weight: 600;
      margin-bottom: 8px;
    }

    .step-list {
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 5px;
      font-size: 11.5px;
      color: var(--muted);
    }

    .step-item.done {
      color: var(--text);
    }

    .step-item .mark {
      display: inline-block;
      width: 14px;
      color: var(--ok);
      font-weight: 700;
    }

    .stats-strip {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      margin-top: 10px;
      text-align: center;
    }

    .stat-box {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px;
    }

    .stat-box strong {
      display: block;
      font-size: 14px;
    }

    .stat-box span {
      font-size: 11px;
      color: var(--muted);
    }

    .ready-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 11px 13px;
      border: 1px solid var(--border);
      border-radius: 10px;
      margin-bottom: 8px;
      background: var(--bg);
    }

    .ready-item-main {
      cursor: pointer;
      flex: 1;
    }

    .ready-item-title {
      font-size: 13px;
      font-weight: 600;
    }

    .ready-item-meta {
      font-size: 11.5px;
      color: var(--muted);
      margin-top: 2px;
    }

    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.8);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 100;
      padding: 18px;
    }

    .modal-backdrop.open {
      display: flex;
    }

    .modal-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      width: 100%;
      max-width: 740px;
      padding: 18px;
      display: grid;
      grid-template-columns: 280px 1fr;
      gap: 18px;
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
      <!-- 1. Источник и интервалы -->
      <div class="card">
        <div class="card-title">1. Источник и интервалы нарезки</div>
        <div class="card-sub">Ссылка используется как источник сегментов (без режима просмотра всего YouTube), либо загрузи файл</div>

        <div class="seg-row">
          <button class="seg-btn active" id="modeLinkBtn">Ссылка на источник</button>
          <button class="seg-btn" id="modeFileBtn">Видеофайл (.mp4/.webm)</button>
        </div>

        <div id="linkInputWrap">
          <label for="videoUrlInput">Ссылка на видео</label>
          <div class="url-box">
            <input type="text" id="videoUrlInput" placeholder="https://youtu.be/... или прямая ссылка на видео" />
            <button class="btn" id="loadUrlBtn">Подключить</button>
          </div>
        </div>

        <div id="fileInputWrap" class="hidden">
          <label for="localVideoFile">Выбрать видеофайл с ПК</label>
          <input type="file" id="localVideoFile" accept="video/*" />
        </div>

        <div class="source-card-box" id="sourceInfoBox">
          <div id="sourceInfoTitle" style="font-weight:600;">Источник не подключён</div>
          <div id="sourceInfoSub" style="color:var(--muted); margin-top:2px;"></div>
        </div>

        <div class="grid-4" style="margin-top:12px;">
          <div>
            <label for="startSecInput">Старт с (сек)</label>
            <input type="number" id="startSecInput" min="0" value="0" />
          </div>
          <div>
            <label for="clipLengthSelect">Длина части</label>
            <select id="clipLengthSelect">
              <option value="10">10 сек</option>
              <option value="15">15 сек</option>
              <option value="20">20 сек</option>
              <option value="30" selected>30 сек</option>
              <option value="45">45 сек</option>
              <option value="60">60 сек</option>
            </select>
          </div>
          <div>
            <label for="clipsCountSelect">Кол-во частей</label>
            <select id="clipsCountSelect">
              <option value="1">1 часть</option>
              <option value="3">3 части</option>
              <option value="5" selected>5 частей</option>
              <option value="8">8 частей</option>
              <option value="10">10 частей</option>
            </select>
          </div>
          <div>
            <label for="gapSecInput">Шаг между частями</label>
            <input type="number" id="gapSecInput" min="0" value="5" />
          </div>
        </div>

        <div class="grid-2">
          <button class="btn" id="addSingleSegmentBtn">+ Добавить 1 свой сегмент</button>
          <button class="btn" id="resetProjectBtn">Сбросить настройки</button>
        </div>
      </div>

      <!-- 2. Качество, плавность и производительность -->
      <div class="card">
        <div class="card-title">2. Качество, плавность и производительность</div>
        <div class="card-sub">Реальное разрешение рендера, частота кадров и режим нагрузки на ПК</div>

        <div class="grid-3">
          <div>
            <label for="qualitySelect">Качество видео</label>
            <select id="qualitySelect">
              <option value="480">480p (Быстро)</option>
              <option value="720" selected>720p HD (Оптимально)</option>
              <option value="1080">1080p Full HD</option>
            </select>
          </div>
          <div>
            <label for="fpsSelect">Частота кадров (FPS)</label>
            <select id="fpsSelect">
              <option value="24">24 FPS</option>
              <option value="30" selected>30 FPS</option>
              <option value="60">60 FPS (Максимально плавно)</option>
            </select>
          </div>
          <div>
            <label for="perfModeSelect">Производительность</label>
            <select id="perfModeSelect">
              <option value="eco">Эко (меньше нагрузка)</option>
              <option value="balanced" selected>Баланс</option>
              <option value="smooth">Плавный поток</option>
            </select>
          </div>
        </div>

        <div class="grid-2">
          <div>
            <label>Плавность анимации: <span id="smoothVal">85%</span></label>
            <input type="range" id="smoothSlider" min="20" max="100" value="85" />
          </div>
          <div>
            <label>Скорость фона: <span id="bgSpeedVal">1.0x</span></label>
            <input type="range" id="bgSpeedSlider" min="0.4" max="2.5" step="0.1" value="1.0" />
          </div>
        </div>
      </div>

      <!-- 3. Фон снизу и обработка видео -->
      <div class="card">
        <div class="card-title">3. Фон снизу и обработка верхнего видео</div>
        <div class="card-sub">Выбор доли экрана, залипательного фона или своего файла + коррекция кадра</div>

        <label>Доля нижнего фона</label>
        <div class="grid-4" id="ratioGrid">
          <div class="ratio-item active" data-bg="50"><strong>50%</strong>Половина</div>
          <div class="ratio-item" data-bg="60"><strong>60%</strong>Больше низ</div>
          <div class="ratio-item" data-bg="70"><strong>70%</strong>Фокус низ</div>
          <div class="ratio-item" data-bg="0"><strong>0%</strong>Целиком</div>
        </div>

        <div class="bg-filter-row" id="bgFilterRow">
          <button class="pill active" data-cat="all">Все</button>
          <button class="pill" data-cat="subway">Subway Surfers</button>
          <button class="pill" data-cat="gta">GTA</button>
          <button class="pill" data-cat="minecraft">Minecraft</button>
          <button class="pill" data-cat="parkour">Паркур</button>
          <button class="pill" data-cat="custom">Свой файл</button>
        </div>
        <div class="bg-grid" id="bgGrid"></div>

        <div id="customBgUploadWrap" class="hidden" style="margin-top:8px;">
          <label for="customBgFileInput">Загрузить свой MP4/WebM на фон</label>
          <input type="file" id="customBgFileInput" accept="video/*" />
        </div>

        <div class="grid-3" style="margin-top:12px;">
          <div>
            <label>Зум верхнего кадра: <span id="zoomVal">100%</span></label>
            <input type="range" id="zoomSlider" min="100" max="160" value="100" />
          </div>
          <div>
            <label>Яркость кадра: <span id="brightVal">100%</span></label>
            <input type="range" id="brightSlider" min="60" max="140" value="100" />
          </div>
          <div>
            <label>Контраст кадра: <span id="contrastVal">100%</span></label>
            <input type="range" id="contrastSlider" min="70" max="150" value="100" />
          </div>
        </div>

        <div class="grid-2">
          <div>
            <label for="dividerColorInput">Цвет разделительной линии</label>
            <input type="color" id="dividerColorInput" value="#3b82f6" />
          </div>
          <div>
            <label>Толщина линии: <span id="dividerThickVal">3px</span></label>
            <input type="range" id="dividerThickSlider" min="0" max="10" value="3" />
          </div>
        </div>

        <div class="toggle-grid">
          <div class="toggle-item"><span>Отзеркалить верх</span><input type="checkbox" id="mirrorCheck" /></div>
          <div class="toggle-item"><span>Виньетка по краям</span><input type="checkbox" id="vignetteCheck" checked /></div>
          <div class="toggle-item"><span>Рамка телефона</span><input type="checkbox" id="frameCheck" checked /></div>
          <div class="toggle-item"><span>Полоса прогресса клипа</span><input type="checkbox" id="barCheck" checked /></div>
        </div>
      </div>

      <!-- 4. Звуки и аудио -->
      <div class="card">
        <div class="card-title">4. Звуки, музыка и эффекты</div>
        <div class="card-sub">Выбор фонового звука, звукового эффекта (SFX) и баланса громкости</div>

        <div class="grid-2">
          <div>
            <label for="soundTrackSelect">Звуковой трек / фон</label>
            <select id="soundTrackSelect">
              <option value="none">Без фонового трека</option>
              <option value="pulse" selected>Энергичный пульс (синтез)</option>
              <option value="lofi">Спокойный Lo-Fi аккорд</option>
              <option value="arcade">Аркадный ритм</option>
            </select>
          </div>
          <div>
            <label for="sfxSelect">Звуковой эффект (SFX)</label>
            <select id="sfxSelect">
              <option value="pop" selected>Мягкий поп при старте</option>
              <option value="whoosh">Свуш перехода</option>
              <option value="tick">Метроном / тик</option>
              <option value="off">Выключен</option>
            </select>
          </div>
        </div>

        <div class="grid-3">
          <div>
            <label>Громкость видео: <span id="volMainVal">80%</span></label>
            <input type="range" id="volMainSlider" min="0" max="100" value="80" />
          </div>
          <div>
            <label>Громкость звука/бит: <span id="volMusicVal">35%</span></label>
            <input type="range" id="volMusicSlider" min="0" max="100" value="35" />
          </div>
          <div>
            <label>Громкость SFX: <span id="volSfxVal">45%</span></label>
            <input type="range" id="volSfxSlider" min="0" max="100" value="45" />
          </div>
        </div>

        <div class="toggle-grid">
          <div class="toggle-item"><span>Тест звука при клике</span><button class="btn" id="testSoundBtn" style="padding:4px 9px; font-size:11px;">Проверить</button></div>
          <div class="toggle-item"><span>Auto-Ducking (приглушение)</span><input type="checkbox" id="duckingCheck" checked /></div>
        </div>
      </div>

      <!-- 5. Текст, шрифты и описание -->
      <div class="card">
        <div class="card-title">5. Текст, шрифты и описание ролика</div>
        <div class="card-sub">Свой заголовок, свой текст субтитров, шрифты, цвета и метаданные</div>

        <div class="grid-2">
          <div>
            <label for="bannerInput">Заголовок сверху</label>
            <input type="text" id="bannerInput" value="Смотри до конца" />
          </div>
          <div>
            <label for="platformSelect">Платформа публикации</label>
            <select id="platformSelect">
              <option value="Shorts">YouTube Shorts</option>
              <option value="Reels">Instagram Reels</option>
              <option value="TikTok">TikTok</option>
            </select>
          </div>
        </div>

        <div style="margin-bottom:10px;">
          <label for="captionInput">Текст субтитров</label>
          <textarea id="captionInput" rows="2">Этот момент никто не ожидал</textarea>
        </div>

        <div class="grid-4">
          <div>
            <label for="fontFamilySelect">Шрифт</label>
            <select id="fontFamilySelect">
              <option value="Inter, sans-serif">Inter</option>
              <option value="Montserrat, sans-serif" selected>Montserrat</option>
              <option value="Unbounded, sans-serif">Unbounded</option>
              <option value="Oswald, sans-serif">Oswald</option>
              <option value="Impact, sans-serif">Impact</option>
              <option value="'Roboto Mono', monospace">Roboto Mono</option>
            </select>
          </div>
          <div>
            <label for="subStyleSelect">Стиль плашки</label>
            <select id="subStyleSelect">
              <option value="box" selected>Цветная плашка</option>
              <option value="white-box">Белая плашка</option>
              <option value="outline">Обводка</option>
            </select>
          </div>
          <div>
            <label for="subPosSelect">Позиция текста</label>
            <select id="subPosSelect">
              <option value="top">Выше центра</option>
              <option value="center" selected>По центру</option>
              <option value="bottom">Ниже центра</option>
            </select>
          </div>
          <div>
            <label>Размер: <span id="fontSizeVal">22px</span></label>
            <input type="range" id="fontSizeSlider" min="14" max="36" value="22" />
          </div>
        </div>

        <div class="grid-3">
          <div>
            <label for="textColorInput">Цвет текста</label>
            <input type="color" id="textColorInput" value="#111111" />
          </div>
          <div>
            <label for="boxColorInput">Цвет плашки</label>
            <input type="color" id="boxColorInput" value="#facc15" />
          </div>
          <div>
            <label>Скругление: <span id="radiusVal">8px</span></label>
            <input type="range" id="radiusSlider" min="0" max="24" value="8" />
          </div>
        </div>

        <div style="margin-bottom:10px;">
          <label for="hashtagsInput">Хештеги и описание</label>
          <input type="text" id="hashtagsInput" value="#нарезка #shorts #рекомендации #lvzhcuts" />
        </div>

        <div class="toggle-grid">
          <div class="toggle-item"><span>Заглавные буквы (КАПС)</span><input type="checkbox" id="capsCheck" checked /></div>
          <div class="toggle-item"><span>Живая пульсация текста</span><input type="checkbox" id="pulseTextCheck" checked /></div>
          <div class="toggle-item"><span>Авто-нумерация частей</span><input type="checkbox" id="autoNumCheck" checked /></div>
          <div class="toggle-item"><span>Копировать теги в буфер</span><button class="btn" id="copyTagsBtn" style="padding:4px 9px; font-size:11px;">Копировать</button></div>
        </div>

        <button class="btn btn-primary" id="startCutBtn">Запустить нарезку и добавить в «Готовые»</button>
      </div>
    </div>

    <!-- Правая колонка: живой Canvas-предпросмотр + этапы -->
    <div>
      <div class="card sticky-col">
        <div class="card-title">Предпросмотр кадра</div>
        <div class="card-sub" id="previewSummary">720p · 30 FPS · Фон 50% · Subway Surfers — Город</div>

        <div class="phone-wrap">
          <div class="phone" id="phoneFrameBox">
            <canvas id="studioCanvas" width="280" height="498"></canvas>
          </div>
        </div>

        <div style="display:flex; gap:8px; margin-bottom:10px;">
          <button class="btn" id="togglePlayBtn" style="flex:1;">Пауза</button>
          <button class="btn" id="exportJsonBtn">Экспорт .json</button>
        </div>

        <div class="progress-box">
          <div class="progress-head">
            <span id="stageLabel">Готово к запуску</span>
            <span id="percentLabel">0%</span>
          </div>
          <ul class="step-list" id="stepList">
            <li class="step-item"><span class="mark">·</span> Подготовка сегментов источника</li>
            <li class="step-item"><span class="mark">·</span> Применение профиля качества и FPS</li>
            <li class="step-item"><span class="mark">·</span> Настройка звука и SFX</li>
            <li class="step-item"><span class="mark">·</span> Нарезка на интервалы</li>
            <li class="step-item"><span class="mark">·</span> Добавление в раздел «Готовые»</li>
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
      <div class="card-title">Готовые нарезки</div>
      <div class="card-sub">Нажми на любую нарезку, чтобы открыть её окно просмотра, изменить текст или скачать .webm</div>
      <div id="readyList" style="font-size:13px; color:var(--muted);">Пока нет готовых нарезок. Нажми «Запустить нарезку» на вкладке «Нарезка».</div>
    </div>
  </section>

  <section id="tab-profile" class="container hidden" style="grid-template-columns: 1fr;">
    <div class="card">
      <div class="card-title">Профиль и параметры студии</div>
      <div class="card-sub">LVZH CUTS · Десктопная сборка</div>
      <p style="font-size:13px; color:var(--muted);" id="profileSummaryText">Активный профиль: 720p · 30 FPS · Баланс</p>
    </div>
  </section>

  <!-- Модальное окно конкретной нарезки -->
  <div class="modal-backdrop" id="clipModal">
    <div class="modal-card">
      <div style="display:flex; justify-content:center;">
        <div class="phone" style="width:260px; height:462px;">
          <canvas id="modalCanvas" width="260" height="462"></canvas>
        </div>
      </div>
      <div style="display:flex; flex-direction:column; justify-content:space-between; gap:10px;">
        <div>
          <div class="card-title" id="modalClipTitle">Часть #1</div>
          <div class="card-sub" id="modalClipMeta">Интервал: 00:00 – 00:30</div>

          <div style="margin-bottom:8px;">
            <label for="modalEditBanner">Заголовок этой нарезки</label>
            <input type="text" id="modalEditBanner" />
          </div>
          <div style="margin-bottom:8px;">
            <label for="modalEditCaption">Субтитры этой нарезки</label>
            <textarea id="modalEditCaption" rows="2"></textarea>
          </div>
          <button class="btn" id="modalApplyBtn" style="width:100%;">Сохранить правки части</button>
        </div>

        <div style="display:flex; flex-direction:column; gap:8px;">
          <button class="btn btn-primary" id="modalExportWebmBtn">Рендер и скачать .webm</button>
          <button class="btn" id="modalCloseBtn">Закрыть</button>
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
      "Подготовка сегментов источника",
      "Применение профиля качества и FPS",
      "Настройка звука и SFX",
      "Нарезка на интервалы",
      "Добавление в раздел «Готовые»"
    ];

    const state = {
      playing: true,
      bgPercent: 50,
      activeCat: "all",
      selectedBg: BACKGROUNDS[0],
      source: { type: "none", label: "Источник не задан", url: "", fileUrl: "", fileObj: null },
      quality: 720,
      fps: 30,
      perfMode: "balanced",
      smoothness: 0.85,
      bgSpeed: 1.0,
      zoom: 1.0,
      bright: 1.0,
      contrast: 1.0,
      dividerColor: "#3b82f6",
      dividerThick: 3,
      mirror: false,
      vignette: true,
      frame: true,
      bar: true,
      soundTrack: "pulse",
      sfx: "pop",
      volMain: 0.8,
      volMusic: 0.35,
      volSfx: 0.45,
      ducking: true,
      banner: "Смотри до конца",
      caption: "Этот момент никто не ожидал",
      platform: "Shorts",
      fontFamily: "Montserrat, sans-serif",
      subStyle: "box",
      subPos: "center",
      fontSize: 22,
      textColor: "#111111",
      boxColor: "#facc15",
      radius: 8,
      hashtags: "#нарезка #shorts #рекомендации #lvzhcuts",
      caps: true,
      pulseText: true,
      autoNum: true,
      readyClips: [],
      simTime: 0,
      activeModalIndex: -1
    };

    const mainVideoEl = document.createElement("video");
    mainVideoEl.muted = true;
    mainVideoEl.loop = true;
    mainVideoEl.playsInline = true;

    const customBgVideoEl = document.createElement("video");
    customBgVideoEl.muted = true;
    customBgVideoEl.loop = true;
    customBgVideoEl.playsInline = true;

    // Web Audio синтезатор для выбора звуков и SFX без внешних файлов
    let audioCtx = null;
    function ensureAudio() {
      if (!audioCtx) {
        const Ctx = window.AudioContext || window.webkitAudioContext;
        if (Ctx) audioCtx = new Ctx();
      }
      if (audioCtx && audioCtx.state === "suspended") {
        audioCtx.resume().catch(() => {});
      }
      return audioCtx;
    }

    function playSfx(typeOverride) {
      const sfxType = typeOverride || state.sfx;
      if (sfxType === "off") return;
      const ctx = ensureAudio();
      if (!ctx) return;

      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      const baseVol = Math.max(0.01, state.volSfx * 0.25);

      if (sfxType === "pop") {
        osc.type = "sine";
        osc.frequency.setValueAtTime(320, now);
        osc.frequency.exponentialRampToValueAtTime(620, now + 0.08);
      } else if (sfxType === "whoosh") {
        osc.type = "triangle";
        osc.frequency.setValueAtTime(180, now);
        osc.frequency.exponentialRampToValueAtTime(520, now + 0.16);
      } else {
        osc.type = "square";
        osc.frequency.setValueAtTime(880, now);
      }

      gain.gain.setValueAtTime(baseVol, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.17);
    }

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

    // Переключение режима источника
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

    function connectLinkSource() {
      const raw = document.getElementById("videoUrlInput").value.trim();
      if (!raw) return;
      state.source = {
        type: "link",
        label: raw,
        url: raw,
        fileUrl: "",
        fileObj: null
      };
      mainVideoEl.removeAttribute("src");
      const box = document.getElementById("sourceInfoBox");
      box.classList.add("visible");
      document.getElementById("sourceInfoTitle").textContent = "Источник подключён как поток нарезки (без плеера YouTube)";
      document.getElementById("sourceInfoSub").textContent = raw;
      playSfx();
      syncAllUI();
    }

    document.getElementById("loadUrlBtn").addEventListener("click", connectLinkSource);
    document.getElementById("videoUrlInput").addEventListener("change", connectLinkSource);

    document.getElementById("localVideoFile").addEventListener("change", e => {
      const file = e.target.files[0];
      if (!file) return;
      const objUrl = URL.createObjectURL(file);
      state.source = {
        type: "file",
        label: file.name,
        url: "",
        fileUrl: objUrl,
        fileObj: file
      };
      mainVideoEl.src = objUrl;
      mainVideoEl.play().catch(() => {});
      const box = document.getElementById("sourceInfoBox");
      box.classList.add("visible");
      document.getElementById("sourceInfoTitle").textContent = "Локальный видеофайл загружен";
      document.getElementById("sourceInfoSub").textContent = file.name;
      playSfx();
      syncAllUI();
    });

    document.getElementById("customBgFileInput").addEventListener("change", e => {
      const file = e.target.files[0];
      if (!file) return;
      customBgVideoEl.src = URL.createObjectURL(file);
      customBgVideoEl.play().catch(() => {});
      state.selectedBg = { id: "custom1", name: file.name, cat: "custom" };
      syncAllUI();
    });

    // Доля нижнего фона
    document.querySelectorAll(".ratio-item").forEach(item => {
      item.addEventListener("click", () => {
        document.querySelectorAll(".ratio-item").forEach(r => r.classList.remove("active"));
        item.classList.add("active");
        state.bgPercent = Number(item.dataset.bg);
        playSfx("tick");
        syncAllUI();
      });
    });

    // Фильтр и выбор фонов
    document.querySelectorAll("#bgFilterRow .pill").forEach(pill => {
      pill.addEventListener("click", () => {
        document.querySelectorAll("#bgFilterRow .pill").forEach(p => p.classList.remove("active"));
        pill.classList.add("active");
        state.activeCat = pill.dataset.cat;
        renderBgList();
      });
    });

    function renderBgList() {
      const grid = document.getElementById("bgGrid");
      grid.innerHTML = "";
      const list = state.activeCat === "all"
        ? BACKGROUNDS
        : BACKGROUNDS.filter(b => b.cat === state.activeCat);

      list.forEach(item => {
        const el = document.createElement("div");
        el.className = "bg-card" + (state.selectedBg.id === item.id ? " active" : "");
        el.innerHTML = `<div>${item.name}</div><div class="bg-cat">${item.cat}</div>`;
        el.addEventListener("click", () => {
          state.selectedBg = item;
          document.getElementById("customBgUploadWrap").classList.toggle("hidden", item.cat !== "custom");
          playSfx("pop");
          renderBgList();
          syncAllUI();
        });
        grid.appendChild(el);
      });
    }

    // Привязка всех контролов
    function bindControls() {
      const bindVal = (id, fn) => {
        const el = document.getElementById(id);
        el.addEventListener("input", () => { fn(el); syncAllUI(); });
        el.addEventListener("change", () => { fn(el); syncAllUI(); });
      };

      bindVal("qualitySelect", el => state.quality = Number(el.value));
      bindVal("fpsSelect", el => state.fps = Number(el.value));
      bindVal("perfModeSelect", el => state.perfMode = el.value);

      bindVal("smoothSlider", el => {
        state.smoothness = Number(el.value) / 100;
        document.getElementById("smoothVal").textContent = el.value + "%";
      });
      bindVal("bgSpeedSlider", el => {
        state.bgSpeed = Number(el.value);
        document.getElementById("bgSpeedVal").textContent = Number(el.value).toFixed(1) + "x";
      });
      bindVal("zoomSlider", el => {
        state.zoom = Number(el.value) / 100;
        document.getElementById("zoomVal").textContent = el.value + "%";
      });
      bindVal("brightSlider", el => {
        state.bright = Number(el.value) / 100;
        document.getElementById("brightVal").textContent = el.value + "%";
      });
      bindVal("contrastSlider", el => {
        state.contrast = Number(el.value) / 100;
        document.getElementById("contrastVal").textContent = el.value + "%";
      });
      bindVal("dividerColorInput", el => state.dividerColor = el.value);
      bindVal("dividerThickSlider", el => {
        state.dividerThick = Number(el.value);
        document.getElementById("dividerThickVal").textContent = el.value + "px";
      });

      bindVal("mirrorCheck", el => state.mirror = el.checked);
      bindVal("vignetteCheck", el => state.vignette = el.checked);
      bindVal("frameCheck", el => {
        state.frame = el.checked;
        document.getElementById("phoneFrameBox").style.borderColor = el.checked ? "#2b3040" : "transparent";
      });
      bindVal("barCheck", el => state.bar = el.checked);

      bindVal("soundTrackSelect", el => state.soundTrack = el.value);
      bindVal("sfxSelect", el => state.sfx = el.value);
      bindVal("volMainSlider", el => {
        state.volMain = Number(el.value) / 100;
        document.getElementById("volMainVal").textContent = el.value + "%";
      });
      bindVal("volMusicSlider", el => {
        state.volMusic = Number(el.value) / 100;
        document.getElementById("volMusicVal").textContent = el.value + "%";
      });
      bindVal("volSfxSlider", el => {
        state.volSfx = Number(el.value) / 100;
        document.getElementById("volSfxVal").textContent = el.value + "%";
      });
      bindVal("duckingCheck", el => state.ducking = el.checked);

      bindVal("bannerInput", el => state.banner = el.value);
      bindVal("captionInput", el => state.caption = el.value);
      bindVal("platformSelect", el => state.platform = el.value);
      bindVal("fontFamilySelect", el => state.fontFamily = el.value);
      bindVal("subStyleSelect", el => state.subStyle = el.value);
      bindVal("subPosSelect", el => state.subPos = el.value);
      bindVal("fontSizeSlider", el => {
        state.fontSize = Number(el.value);
        document.getElementById("fontSizeVal").textContent = el.value + "px";
      });
      bindVal("textColorInput", el => state.textColor = el.value);
      bindVal("boxColorInput", el => state.boxColor = el.value);
      bindVal("radiusSlider", el => {
        state.radius = Number(el.value);
        document.getElementById("radiusVal").textContent = el.value + "px";
      });
      bindVal("hashtagsInput", el => state.hashtags = el.value);
      bindVal("capsCheck", el => state.caps = el.checked);
      bindVal("pulseTextCheck", el => state.pulseText = el.checked);
      bindVal("autoNumCheck", el => state.autoNum = el.checked);
    }

    function syncAllUI() {
      const count = Number(document.getElementById("clipsCountSelect").value);
      document.getElementById("statTotal").textContent = count;
      document.getElementById("previewSummary").textContent =
        `${state.quality}p · ${state.fps} FPS · Фон ${state.bgPercent}% · ${state.selectedBg.name}`;
      document.getElementById("profileSummaryText").textContent =
        `Активный профиль: ${state.quality}p · ${state.fps} FPS · Режим: ${state.perfMode} · Звук: ${state.soundTrack}`;
    }

    // Отрисовка сцены на Canvas (используется в превью, модальном окне и рендере .webm)
    function drawScene(ctx, w, h, t, clipObj) {
      const cfg = clipObj || {
        bgPercent: state.bgPercent,
        selectedBg: state.selectedBg,
        zoom: state.zoom,
        bright: state.bright,
        contrast: state.contrast,
        mirror: state.mirror,
        vignette: state.vignette,
        bar: state.bar,
        dividerColor: state.dividerColor,
        dividerThick: state.dividerThick,
        banner: state.banner,
        caption: state.caption,
        fontFamily: state.fontFamily,
        subStyle: state.subStyle,
        subPos: state.subPos,
        fontSize: state.fontSize,
        textColor: state.textColor,
        boxColor: state.boxColor,
        radius: state.radius,
        caps: state.caps,
        pulseText: state.pulseText
      };

      const scaleFactor = w / 280;
      const botH = cfg.bgPercent === 0 ? 0 : Math.round(h * (cfg.bgPercent / 100));
      const topH = h - botH;

      // Верхняя область
      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, w, topH);
      ctx.clip();

      ctx.fillStyle = "#12151f";
      ctx.fillRect(0, 0, w, topH);

      ctx.filter = `brightness(${cfg.bright}) contrast(${cfg.contrast})`;
      if (state.source.type === "file" && mainVideoEl.readyState >= 2) {
        const vw = mainVideoEl.videoWidth || 16;
        const vh = mainVideoEl.videoHeight || 9;
        const sc = Math.max(w / vw, topH / vh) * cfg.zoom;
        const dw = vw * sc;
        const dh = vh * sc;
        const dx = (w - dw) / 2;
        const dy = (topH - dh) / 2;
        ctx.save();
        if (cfg.mirror) {
          ctx.translate(w, 0);
          ctx.scale(-1, 1);
        }
        ctx.drawImage(mainVideoEl, dx, dy, dw, dh);
        ctx.restore();
      } else {
        // Плавная сетка и маркер сегмента когда источник не локальный файл
        ctx.strokeStyle = "rgba(255,255,255,0.06)";
        ctx.lineWidth = 1;
        const gridStep = 24 * scaleFactor;
        const shift = (t * 24 * scaleFactor) % gridStep;
        for (let x = shift; x < w; x += gridStep) {
          ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, topH); ctx.stroke();
        }
        for (let y = shift; y < topH; y += gridStep) {
          ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
        }
        ctx.fillStyle = "#94a3b8";
        ctx.font = `600 ${Math.round(11 * scaleFactor)}px Inter, sans-serif`;
        ctx.textAlign = "center";
        const srcLabel = state.source.type === "link" ? "ПОТОК ПО ССЫЛКЕ" : "СЕГМЕНТ НАРЕЗКИ";
        ctx.fillText(srcLabel, w / 2, topH * 0.25);
      }
      ctx.filter = "none";

      // Верхний баннер
      const bannerText = (cfg.banner || "").trim();
      if (bannerText) {
        const bw = w - 28 * scaleFactor;
        const bh = 28 * scaleFactor;
        const bx = 14 * scaleFactor;
        const by = 14 * scaleFactor;
        ctx.fillStyle = "rgba(11, 12, 16, 0.88)";
        ctx.beginPath();
        ctx.roundRect(bx, by, bw, bh, 7 * scaleFactor);
        ctx.fill();
        ctx.fillStyle = "#f3f4f6";
        ctx.font = `700 ${Math.round(11.5 * scaleFactor)}px ${cfg.fontFamily}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(bannerText.slice(0, 38), w / 2, by + bh / 2);
      }

      // Субтитры
      const rawCap = (cfg.caption || "").trim();
      if (rawCap) {
        const capText = cfg.caps ? rawCap.toUpperCase() : rawCap;
        const pulse = cfg.pulseText ? (1 + Math.sin(t * 6) * 0.025) : 1;
        let cy = topH * 0.56;
        if (cfg.subPos === "top") cy = topH * 0.38;
        if (cfg.subPos === "bottom") cy = topH * 0.76;

        ctx.save();
        ctx.translate(w / 2, cy);
        ctx.scale(pulse, pulse);
        const fSize = Math.round(cfg.fontSize * scaleFactor * 0.72);
        ctx.font = `800 ${fSize}px ${cfg.fontFamily}`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";

        const metrics = ctx.measureText(capText.slice(0, 28));
        const padX = 12 * scaleFactor;
        const padY = 6 * scaleFactor;
        const boxW = Math.min(w - 24 * scaleFactor, metrics.width + padX * 2);
        const boxH = fSize + padY * 2;

        if (cfg.subStyle === "box" || cfg.subStyle === "white-box") {
          ctx.fillStyle = cfg.subStyle === "white-box" ? "#ffffff" : cfg.boxColor;
          ctx.beginPath();
          ctx.roundRect(-boxW / 2, -boxH / 2, boxW, boxH, cfg.radius * scaleFactor);
          ctx.fill();
          ctx.fillStyle = cfg.textColor;
        } else {
          ctx.lineWidth = 3 * scaleFactor;
          ctx.strokeStyle = "#000000";
          ctx.strokeText(capText.slice(0, 28), 0, 0);
          ctx.fillStyle = cfg.boxColor;
        }
        ctx.fillText(capText.slice(0, 28), 0, 0);
        ctx.restore();
      }
      ctx.restore();

      // Нижняя область (залипательный фон или свой файл)
      if (botH > 0) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(0, topH, w, botH);
        ctx.clip();

        if (cfg.selectedBg.cat === "custom" && customBgVideoEl.readyState >= 2) {
          ctx.drawImage(customBgVideoEl, 0, topH, w, botH);
        } else {
          ctx.translate(0, topH);
          drawBgPattern(ctx, w, botH, cfg.selectedBg.id, t * state.bgSpeed);
          ctx.translate(0, -topH);
        }

        if (cfg.dividerThick > 0) {
          ctx.fillStyle = cfg.dividerColor;
          ctx.fillRect(0, topH - cfg.dividerThick / 2, w, cfg.dividerThick);
        }

        ctx.fillStyle = "rgba(11, 12, 16, 0.78)";
        ctx.fillRect(8 * scaleFactor, topH + botH - 22 * scaleFactor, 150 * scaleFactor, 16 * scaleFactor);
        ctx.fillStyle = "#e5e7eb";
        ctx.font = `600 ${Math.round(9.5 * scaleFactor)}px Inter, sans-serif`;
        ctx.textAlign = "left";
        ctx.fillText(cfg.selectedBg.name.slice(0, 26), 12 * scaleFactor, topH + botH - 11 * scaleFactor);
        ctx.restore();
      }

      if (cfg.vignette) {
        const grad = ctx.createRadialGradient(w / 2, h / 2, w * 0.25, w / 2, h / 2, h * 0.7);
        grad.addColorStop(0, "rgba(0,0,0,0)");
        grad.addColorStop(1, "rgba(0,0,0,0.38)");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);
      }

      if (cfg.bar) {
        const prog = ((t % 10) / 10);
        ctx.fillStyle = "rgba(255,255,255,0.18)";
        ctx.fillRect(0, h - 4 * scaleFactor, w, 4 * scaleFactor);
        ctx.fillStyle = cfg.dividerColor;
        ctx.fillRect(0, h - 4 * scaleFactor, w * prog, 4 * scaleFactor);
      }
    }

    function drawBgPattern(ctx, w, h, bgId, t) {
      if (bgId.startsWith("sw")) {
        ctx.fillStyle = bgId === "sw2" ? "#0d111a" : "#152238";
        ctx.fillRect(0, 0, w, h);
        const horizon = h * 0.2;
        ctx.fillStyle = "#1f2937";
        ctx.beginPath();
        ctx.moveTo(w * 0.34, horizon); ctx.lineTo(w * 0.66, horizon);
        ctx.lineTo(w * 0.96, h); ctx.lineTo(w * 0.04, h);
        ctx.closePath(); ctx.fill();

        ctx.strokeStyle = bgId === "sw2" ? "#38bdf8" : "#f59e0b";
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
          ctx.beginPath(); ctx.moveTo(w / 2 - hw, y); ctx.lineTo(w / 2 + hw, y); ctx.stroke();
        }

        const runnerX = w / 2 + Math.sin(t * 2.4) * (w * 0.22);
        const runnerY = h - 34 - Math.abs(Math.sin(t * 5.2)) * 20;
        ctx.fillStyle = "#ef4444";
        ctx.beginPath(); ctx.arc(runnerX, runnerY, 12, 0, Math.PI * 2); ctx.fill();
      } else if (bgId.startsWith("gta")) {
        ctx.fillStyle = "#090d16";
        ctx.fillRect(0, 0, w, h);
        const horizon = h * 0.28;
        ctx.fillStyle = "#18181b";
        ctx.beginPath();
        ctx.moveTo(w * 0.36, horizon); ctx.lineTo(w * 0.64, horizon);
        ctx.lineTo(w, h); ctx.lineTo(0, h);
        ctx.closePath(); ctx.fill();

        ctx.strokeStyle = bgId === "gta2" ? "#f97316" : "#e2e8f0";
        ctx.lineWidth = 3;
        const dash = (t * 230) % 34;
        for (let y = horizon + dash; y < h; y += 34) {
          ctx.beginPath(); ctx.moveTo(w / 2, y); ctx.lineTo(w / 2, y + 14); ctx.stroke();
        }
        const cx = w / 2 + Math.sin(t * 1.8) * (w * 0.22) - 22;
        const cy = h - 50 + (bgId === "gta2" ? -Math.abs(Math.sin(t * 3)) * 22 : 0);
        ctx.fillStyle = "#2563eb";
        ctx.fillRect(cx, cy, 44, 20);
      } else if (bgId.startsWith("mc")) {
        ctx.fillStyle = "#1e3a5f";
        ctx.fillRect(0, 0, w, h);
        for (let i = 0; i < 6; i++) {
          const bx = ((w - ((t * 95 + i * 75) % (w + 70))) - 35);
          const by = h * 0.56 + Math.sin(i * 1.7) * 28;
          ctx.fillStyle = "#78350f"; ctx.fillRect(bx, by, 40, 24);
          ctx.fillStyle = "#22c55e"; ctx.fillRect(bx, by, 40, 6);
        }
        const py = h * 0.44 - Math.abs(Math.sin(t * 4.4)) * 30;
        ctx.fillStyle = "#06b6d4"; ctx.fillRect(w * 0.34, py, 18, 24);
      } else {
        ctx.fillStyle = "#111827";
        ctx.fillRect(0, 0, w, h);
        for (let i = 0; i < 4; i++) {
          const rx = ((w - ((t * 110 + i * 110) % (w + 110))) - 55);
          const rh = 64 + (i % 3) * 20;
          ctx.fillStyle = "#1f2937"; ctx.fillRect(rx, h - rh, 82, rh);
        }
        const ry = h - 88 - Math.abs(Math.sin(t * 4.2)) * 28;
        ctx.fillStyle = "#f97316";
        ctx.beginPath(); ctx.arc(w * 0.35, ry, 10, 0, Math.PI * 2); ctx.fill();
      }
    }

    const studioCanvas = document.getElementById("studioCanvas");
    const studioCtx = studioCanvas.getContext("2d");
    const modalCanvas = document.getElementById("modalCanvas");
    const modalCtx = modalCanvas.getContext("2d");

    let lastFrameTime = performance.now();
    function loop(now) {
      const rawDt = (now - lastFrameTime) / 1000;
      lastFrameTime = now;
      const clampedDt = Math.min(rawDt, 0.05);
      const effectiveDt = clampedDt * (0.5 + state.smoothness * 0.5);

      if (state.playing) {
        state.simTime += effectiveDt;
      }

      drawScene(studioCtx, studioCanvas.width, studioCanvas.height, state.simTime, null);

      if (document.getElementById("clipModal").classList.contains("open") && state.activeModalIndex >= 0) {
        const clip = state.readyClips[state.activeModalIndex];
        drawScene(modalCtx, modalCanvas.width, modalCanvas.height, state.simTime, clip);
      }

      requestAnimationFrame(loop);
    }
    requestAnimationFrame(loop);

    document.getElementById("togglePlayBtn").addEventListener("click", () => {
      state.playing = !state.playing;
      document.getElementById("togglePlayBtn").textContent = state.playing ? "Пауза" : "Пуск";
      if (state.playing) mainVideoEl.play().catch(() => {});
      else mainVideoEl.pause();
    });

    document.getElementById("testSoundBtn").addEventListener("click", () => playSfx());

    document.getElementById("copyTagsBtn").addEventListener("click", () => {
      navigator.clipboard?.writeText(state.hashtags).catch(() => {});
      playSfx("pop");
    });

    document.getElementById("exportJsonBtn").addEventListener("click", () => {
      const data = JSON.stringify({
        source: state.source.label,
        quality: state.quality,
        fps: state.fps,
        bgPercent: state.bgPercent,
        bg: state.selectedBg.name,
        soundTrack: state.soundTrack,
        readyClips: state.readyClips.map(c => ({
          title: c.banner,
          startSec: c.startSec,
          endSec: c.endSec,
          caption: c.caption
        }))
      }, null, 2);
      const blob = new Blob([data], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "lvzh-cuts-project.json";
      a.click();
    });

    document.getElementById("resetProjectBtn").addEventListener("click", () => {
      state.bgPercent = 50;
      state.zoom = 1.0;
      state.bright = 1.0;
      state.contrast = 1.0;
      state.banner = "Смотри до конца";
      state.caption = "Этот момент никто не ожидал";
      document.getElementById("bannerInput").value = state.banner;
      document.getElementById("captionInput").value = state.caption;
      syncAllUI();
    });

    function createClipObjects(count, customStartSec) {
      const startBase = customStartSec !== undefined ? customStartSec : Number(document.getElementById("startSecInput").value || 0);
      const lenSec = Number(document.getElementById("clipLengthSelect").value || 30);
      const gapSec = Number(document.getElementById("gapSecInput").value || 0);
      const baseBanner = (document.getElementById("bannerInput").value || "Нарезка").trim();
      const baseCaption = (document.getElementById("captionInput").value || "Момент").trim();

      const list = [];
      for (let i = 0; i < count; i++) {
        const sSec = startBase + i * (lenSec + gapSec);
        const eSec = sSec + lenSec;
        const title = state.autoNum && count > 1 ? `${baseBanner} · Часть ${i + 1}` : baseBanner;
        list.push({
          id: Date.now() + i + Math.random(),
          partNum: i + 1,
          banner: title,
          caption: baseCaption,
          startSec: sSec,
          endSec: eSec,
          quality: state.quality,
          fps: state.fps,
          bgPercent: state.bgPercent,
          selectedBg: { ...state.selectedBg },
          zoom: state.zoom,
          bright: state.bright,
          contrast: state.contrast,
          mirror: state.mirror,
          vignette: state.vignette,
          bar: state.bar,
          dividerColor: state.dividerColor,
          dividerThick: state.dividerThick,
          fontFamily: state.fontFamily,
          subStyle: state.subStyle,
          subPos: state.subPos,
          fontSize: state.fontSize,
          textColor: state.textColor,
          boxColor: state.boxColor,
          radius: state.radius,
          caps: state.caps,
          pulseText: state.pulseText,
          source: { ...state.source }
        });
      }
      return list;
    }

    function appendClipsToReady(newClips) {
      state.readyClips = newClips.concat(state.readyClips);
      renderReadyList();
    }

    // Запуск полной нарезки по шагам
    let cutTimer = null;
    document.getElementById("startCutBtn").addEventListener("click", () => {
      if (cutTimer) clearInterval(cutTimer);
      playSfx();
      const count = Number(document.getElementById("clipsCountSelect").value || 5);
      const stepEls = document.querySelectorAll("#stepList .step-item");
      stepEls.forEach(el => {
        el.classList.remove("done");
        el.querySelector(".mark").textContent = "·";
      });

      document.getElementById("statWork").textContent = count;
      document.getElementById("statReady").textContent = 0;

      let idx = 0;
      cutTimer = setInterval(() => {
        if (idx < STEPS.length) {
          stepEls[idx].classList.add("done");
          stepEls[idx].querySelector(".mark").textContent = "✓";
          document.getElementById("stageLabel").textContent = STEPS[idx];
          document.getElementById("percentLabel").textContent = Math.round(((idx + 1) / STEPS.length) * 100) + "%";
          idx++;
        } else {
          clearInterval(cutTimer);
          const created = createClipObjects(count);
          appendClipsToReady(created);
          document.getElementById("stageLabel").textContent = "Готово";
          document.getElementById("percentLabel").textContent = "100%";
          document.getElementById("statWork").textContent = 0;
          document.getElementById("statReady").textContent = count;
        }
      }, 280);
    });

    // Ручное добавление 1 сегмента сразу в «Готовые»
    document.getElementById("addSingleSegmentBtn").addEventListener("click", () => {
      playSfx("pop");
      const seg = createClipObjects(1);
      appendClipsToReady(seg);
      document.getElementById("statReady").textContent = state.readyClips.length;
    });

    function fmtSec(sec) {
      const m = Math.floor(sec / 60);
      const s = Math.floor(sec % 60);
      return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    }

    function renderReadyList() {
      document.getElementById("readyBadgeCount").textContent = state.readyClips.length;
      const wrap = document.getElementById("readyList");
      if (!state.readyClips.length) {
        wrap.textContent = "Пока нет готовых нарезок.";
        return;
      }
      wrap.innerHTML = "";
      state.readyClips.forEach((clip, i) => {
        const row = document.createElement("div");
        row.className = "ready-item";
        row.innerHTML = `
          <div class="ready-item-main">
            <div class="ready-item-title">${clip.banner}</div>
            <div class="ready-item-meta">${fmtSec(clip.startSec)} – ${fmtSec(clip.endSec)} · ${clip.quality}p · ${clip.fps} FPS · Фон: ${clip.selectedBg.name}</div>
          </div>
          <div style="display:flex; gap:6px;">
            <button class="btn open-clip-btn" type="button">Открыть</button>
            <button class="btn del-clip-btn" type="button">Удалить</button>
          </div>
        `;
        row.querySelector(".ready-item-main").addEventListener("click", () => openModal(i));
        row.querySelector(".open-clip-btn").addEventListener("click", () => openModal(i));
        row.querySelector(".del-clip-btn").addEventListener("click", () => {
          state.readyClips.splice(i, 1);
          renderReadyList();
        });
        wrap.appendChild(row);
      });
    }

    function openModal(index) {
      state.activeModalIndex = index;
      const clip = state.readyClips[index];
      document.getElementById("modalClipTitle").textContent = clip.banner;
      document.getElementById("modalClipMeta").textContent =
        `Интервал: ${fmtSec(clip.startSec)} – ${fmtSec(clip.endSec)} · ${clip.quality}p · ${clip.fps} FPS`;
      document.getElementById("modalEditBanner").value = clip.banner;
      document.getElementById("modalEditCaption").value = clip.caption;
      if (clip.source.type === "file" && clip.source.fileUrl) {
        mainVideoEl.src = clip.source.fileUrl;
        mainVideoEl.currentTime = clip.startSec;
        mainVideoEl.play().catch(() => {});
      }
      document.getElementById("clipModal").classList.add("open");
    }

    document.getElementById("modalApplyBtn").addEventListener("click", () => {
      if (state.activeModalIndex < 0) return;
      const clip = state.readyClips[state.activeModalIndex];
      clip.banner = document.getElementById("modalEditBanner").value.trim() || clip.banner;
      clip.caption = document.getElementById("modalEditCaption").value.trim() || clip.caption;
      document.getElementById("modalClipTitle").textContent = clip.banner;
      renderReadyList();
    });

    document.getElementById("modalCloseBtn").addEventListener("click", () => {
      document.getElementById("clipModal").classList.remove("open");
      state.activeModalIndex = -1;
    });

    // Реальный рендер выбранной нарезки с учётом качества (480 / 720 / 1080) и FPS
    document.getElementById("modalExportWebmBtn").addEventListener("click", () => {
      if (state.activeModalIndex < 0) return;
      const clip = state.readyClips[state.activeModalIndex];
      const targetH = Number(clip.quality) || 720;
      const targetW = Math.round((targetH * 9) / 16);
      const targetFps = Number(clip.fps) || 30;

      const off = document.createElement("canvas");
      off.width = targetW;
      off.height = targetH;
      const octx = off.getContext("2d");

      const stream = off.captureStream(targetFps);
      const recorder = new MediaRecorder(stream, { mimeType: "video/webm" });
      const chunks = [];
      recorder.ondataavailable = e => { if (e.data.size > 0) chunks.push(e.data); };
      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: "video/webm" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `lvzh-cut-${clip.quality}p-${clip.partNum}.webm`;
        a.click();
      };

      let localT = 0;
      const stepMs = Math.round(1000 / targetFps);
      recorder.start();
      const iv = setInterval(() => {
        localT += 1 / targetFps;
        drawScene(octx, targetW, targetH, localT, clip);
      }, stepMs);

      setTimeout(() => {
        clearInterval(iv);
        if (recorder.state !== "inactive") recorder.stop();
      }, 3000);
    });

    renderBgList();
    bindControls();
    syncAllUI();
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
