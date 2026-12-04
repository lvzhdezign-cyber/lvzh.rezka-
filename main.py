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
  <title>VIBE CLIPPER PRO - Студия нарезки Shorts / Reels / TikTok</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@600;800;900&family=Montserrat:wght@500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg-deep: #06070d;
      --bg-panel: rgba(15, 18, 32, 0.62);
      --bg-card: rgba(24, 29, 52, 0.55);
      --border-glass: rgba(255, 255, 255, 0.14);
      --neon-cyan: #00f5d4;
      --neon-pink: #ff2a85;
      --neon-purple: #8b5cf6;
      --text-main: #f8fafc;
      --text-muted: #94a3b8;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      user-select: none;
    }

    body {
      font-family: 'Montserrat', sans-serif;
      background-color: var(--bg-deep);
      color: var(--text-main);
      min-height: 100vh;
      overflow-x: hidden;
      position: relative;
    }

    .ambient-canvas {
      position: fixed;
      inset: 0;
      pointer-events: none;
      z-index: 0;
      overflow: hidden;
    }

    .flare {
      position: absolute;
      border-radius: 50%;
      filter: blur(95px);
      opacity: 0.55;
      mix-blend-mode: screen;
      animation: floatFlare 14s ease-in-out infinite alternate;
    }

    .flare-1 {
      width: 520px;
      height: 520px;
      top: -140px;
      left: -100px;
      background: radial-gradient(circle, rgba(255, 42, 133, 0.85) 0%, rgba(139, 92, 246, 0) 70%);
    }

    .flare-2 {
      width: 600px;
      height: 600px;
      bottom: -180px;
      right: -120px;
      background: radial-gradient(circle, rgba(0, 245, 212, 0.75) 0%, rgba(59, 130, 246, 0) 70%);
      animation-delay: -5s;
    }

    .flare-3 {
      width: 420px;
      height: 420px;
      top: 35%;
      left: 42%;
      background: radial-gradient(circle, rgba(139, 92, 246, 0.7) 0%, rgba(255, 209, 102, 0) 70%);
      animation-duration: 18s;
    }

    .anamorphic-beam {
      position: fixed;
      top: 18%;
      left: -20%;
      width: 140%;
      height: 3px;
      background: linear-gradient(90deg, transparent 0%, rgba(0, 245, 212, 0.15) 30%, rgba(255, 255, 255, 0.85) 50%, rgba(255, 42, 133, 0.2) 70%, transparent 100%);
      filter: blur(2px);
      box-shadow: 0 0 28px 6px rgba(0, 245, 212, 0.45), 0 0 60px 14px rgba(139, 92, 246, 0.35);
      opacity: 0.65;
      pointer-events: none;
      z-index: 0;
      animation: beamPulse 7s ease-in-out infinite alternate;
    }

    @keyframes floatFlare {
      0% { transform: translate(0, 0) scale(1); }
      50% { transform: translate(45px, 30px) scale(1.12); }
      100% { transform: translate(-30px, 50px) scale(0.95); }
    }

    @keyframes beamPulse {
      0% { opacity: 0.35; transform: scaleX(0.95) translateY(0); }
      100% { opacity: 0.85; transform: scaleX(1.04) translateY(8px); }
    }

    .glossy-box {
      position: relative;
      background: var(--bg-panel);
      backdrop-filter: blur(22px) saturate(160%);
      -webkit-backdrop-filter: blur(22px) saturate(160%);
      border: 1px solid var(--border-glass);
      box-shadow:
        0 20px 50px rgba(0, 0, 0, 0.55),
        inset 0 1px 1px rgba(255, 255, 255, 0.25);
      overflow: hidden;
    }

    .glossy-box::before {
      content: "";
      position: absolute;
      top: 0;
      left: -120%;
      width: 70%;
      height: 100%;
      background: linear-gradient(
        115deg,
        transparent 0%,
        rgba(255, 255, 255, 0.04) 40%,
        rgba(255, 255, 255, 0.18) 50%,
        rgba(255, 255, 255, 0.04) 60%,
        transparent 100%
      );
      transform: skewX(-20deg);
      transition: left 0.85s ease;
      pointer-events: none;
    }

    .glossy-box:hover::before {
      left: 160%;
    }

    header {
      position: relative;
      z-index: 10;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 14px 26px;
      margin: 14px 18px 0;
      border-radius: 20px;
    }

    .logo-wrap {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .logo-badge {
      width: 42px;
      height: 42px;
      border-radius: 14px;
      background: linear-gradient(135deg, var(--neon-pink), var(--neon-purple), var(--neon-cyan));
      display: grid;
      place-items: center;
      font-family: 'Unbounded', sans-serif;
      font-weight: 900;
      font-size: 18px;
      color: #fff;
      box-shadow: 0 0 24px rgba(255, 42, 133, 0.65), inset 0 2px 4px rgba(255,255,255,0.6);
    }

    .logo-title {
      font-family: 'Unbounded', sans-serif;
      font-weight: 900;
      font-size: 18px;
      letter-spacing: 0.5px;
      background: linear-gradient(90deg, #fff 0%, var(--neon-cyan) 50%, var(--neon-pink) 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }

    .logo-sub {
      font-size: 11px;
      color: var(--text-muted);
      font-weight: 600;
      letter-spacing: 0.8px;
      text-transform: uppercase;
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .btn-gloss {
      position: relative;
      border: none;
      border-radius: 14px;
      padding: 11px 20px;
      font-family: 'Montserrat', sans-serif;
      font-weight: 800;
      font-size: 13px;
      color: #fff;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.18);
      box-shadow: 0 6px 20px rgba(0,0,0,0.35), inset 0 1px 1px rgba(255,255,255,0.3);
      transition: all 0.22s ease;
      overflow: hidden;
    }

    .btn-gloss:hover {
      transform: translateY(-2px);
      border-color: var(--neon-cyan);
      box-shadow: 0 10px 26px rgba(0, 245, 212, 0.3), inset 0 1px 2px rgba(255,255,255,0.5);
    }

    .btn-primary {
      background: linear-gradient(135deg, #ff2a85 0%, #8b5cf6 52%, #00f5d4 100%);
      background-size: 200% 200%;
      animation: gradientShift 5s ease infinite;
      border: 1px solid rgba(255,255,255,0.45);
      box-shadow: 0 0 28px rgba(255, 42, 133, 0.55), inset 0 2px 3px rgba(255,255,255,0.65);
    }

    @keyframes gradientShift {
      0% { background-position: 0% 50%; }
      50% { background-position: 100% 50%; }
      100% { background-position: 0% 50%; }
    }

    .studio-grid {
      position: relative;
      z-index: 5;
      display: grid;
      grid-template-columns: 340px 1fr 340px;
      gap: 18px;
      padding: 18px;
      min-height: calc(100vh - 96px);
    }

    @media (max-width: 1180px) {
      .studio-grid {
        grid-template-columns: 1fr;
      }
    }

    .panel {
      border-radius: 24px;
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    .panel-title {
      font-family: 'Unbounded', sans-serif;
      font-size: 13px;
      font-weight: 800;
      letter-spacing: 0.6px;
      text-transform: uppercase;
      color: #fff;
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .panel-title span.dot {
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: var(--neon-cyan);
      box-shadow: 0 0 12px var(--neon-cyan);
    }

    .upload-zone {
      border: 1.5px dashed rgba(0, 245, 212, 0.45);
      border-radius: 18px;
      padding: 16px;
      text-align: center;
      background: rgba(0, 245, 212, 0.04);
      cursor: pointer;
      transition: all 0.25s ease;
      position: relative;
    }

    .upload-zone:hover {
      background: rgba(0, 245, 212, 0.11);
      border-color: var(--neon-cyan);
      box-shadow: 0 0 24px rgba(0, 245, 212, 0.22);
      transform: translateY(-1px);
    }

    .upload-zone.pink {
      border-color: rgba(255, 42, 133, 0.45);
      background: rgba(255, 42, 133, 0.04);
    }

    .upload-zone.pink:hover {
      background: rgba(255, 42, 133, 0.11);
      border-color: var(--neon-pink);
      box-shadow: 0 0 24px rgba(255, 42, 133, 0.25);
    }

    .upload-zone h4 {
      font-size: 13px;
      font-weight: 800;
      margin-bottom: 4px;
    }

    .upload-zone p {
      font-size: 11px;
      color: var(--text-muted);
    }

    .control-group {
      display: flex;
      flex-direction: column;
      gap: 8px;
      background: var(--bg-card);
      padding: 14px;
      border-radius: 16px;
      border: 1px solid rgba(255, 255, 255, 0.08);
    }

    .control-label {
      display: flex;
      justify-content: space-between;
      font-size: 12px;
      font-weight: 700;
      color: #e2e8f0;
    }

    .control-label span.val {
      color: var(--neon-cyan);
      font-weight: 800;
    }

    input[type="text"], textarea, select {
      width: 100%;
      background: rgba(7, 9, 18, 0.75);
      border: 1px solid rgba(255, 255, 255, 0.15);
      border-radius: 12px;
      padding: 10px 12px;
      color: #fff;
      font-family: 'Montserrat', sans-serif;
      font-size: 13px;
      font-weight: 600;
      outline: none;
    }

    input[type="text"]:focus, textarea:focus {
      border-color: var(--neon-cyan);
      box-shadow: 0 0 16px rgba(0, 245, 212, 0.25);
    }

    input[type="range"] {
      -webkit-appearance: none;
      width: 100%;
      height: 6px;
      border-radius: 99px;
      background: rgba(255, 255, 255, 0.14);
      outline: none;
    }

    input[type="range"]::-webkit-slider-thumb {
      -webkit-appearance: none;
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--neon-cyan), var(--neon-purple));
      border: 2px solid #fff;
      box-shadow: 0 0 14px var(--neon-cyan);
      cursor: pointer;
    }

    .chip-row {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }

    .chip {
      padding: 9px 6px;
      border-radius: 12px;
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(255, 255, 255, 0.12);
      color: #cbd5e1;
      font-size: 11px;
      font-weight: 800;
      text-align: center;
      cursor: pointer;
      transition: all 0.2s ease;
    }

    .chip.active {
      background: linear-gradient(135deg, rgba(255, 42, 133, 0.35), rgba(0, 245, 212, 0.35));
      border-color: var(--neon-cyan);
      color: #fff;
      box-shadow: 0 0 18px rgba(0, 245, 212, 0.3);
    }

    .stage-center {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }

    .phone-frame {
      position: relative;
      width: 330px;
      height: 586px;
      border-radius: 34px;
      padding: 10px;
      background: linear-gradient(145deg, rgba(255,255,255,0.28), rgba(255,255,255,0.04));
      box-shadow:
        0 30px 70px rgba(0, 0, 0, 0.75),
        0 0 50px rgba(139, 92, 246, 0.35),
        inset 0 1px 2px rgba(255, 255, 255, 0.6);
    }

    .phone-frame::after {
      content: "";
      position: absolute;
      inset: 10px;
      border-radius: 26px;
      background: linear-gradient(125deg, rgba(255,255,255,0.18) 0%, rgba(255,255,255,0.03) 32%, transparent 55%);
      pointer-events: none;
      z-index: 4;
    }

    canvas#previewCanvas {
      width: 100%;
      height: 100%;
      border-radius: 26px;
      background: #090b14;
      display: block;
    }

    .timeline-bar {
      width: 100%;
      max-width: 560px;
      border-radius: 20px;
      padding: 14px 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .playback-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }

    .time-pill {
      font-family: 'Unbounded', sans-serif;
      font-size: 11px;
      padding: 6px 12px;
      border-radius: 99px;
      background: rgba(0, 245, 212, 0.14);
      border: 1px solid rgba(0, 245, 212, 0.35);
      color: var(--neon-cyan);
    }

    .status-toast {
      position: fixed;
      bottom: 22px;
      right: 22px;
      z-index: 99;
      padding: 14px 20px;
      border-radius: 16px;
      background: rgba(12, 16, 30, 0.92);
      border: 1px solid var(--neon-cyan);
      box-shadow: 0 0 30px rgba(0, 245, 212, 0.4);
      font-size: 13px;
      font-weight: 700;
      display: none;
    }
  </style>
</head>
<body>

  <div class="ambient-canvas">
    <div class="flare flare-1"></div>
    <div class="flare flare-2"></div>
    <div class="flare flare-3"></div>
    <div class="anamorphic-beam"></div>
  </div>

  <header class="glossy-box">
    <div class="logo-wrap">
      <div class="logo-badge">VC</div>
      <div>
        <div class="logo-title">VIBE CLIPPER PRO</div>
        <div class="logo-sub">Glossy Shorts &amp; Split-Screen Studio</div>
      </div>
    </div>

    <div class="header-actions">
      <button class="btn-gloss" id="demoModeBtn">✨ Демо-режим</button>
      <button class="btn-gloss btn-primary" id="exportBtn">⚡ Скачать клип (.webm)</button>
    </div>
  </header>

  <main class="studio-grid">
    <section class="panel glossy-box">
      <div class="panel-title"><span class="dot"></span> 1. Видео и Split-Screen</div>

      <label class="upload-zone" for="mainVideoInput">
        <h4>🎬 Основное видео (верх)</h4>
        <p id="mainVideoName">Нажми, чтобы выбрать MP4 / WebM</p>
        <input type="file" id="mainVideoInput" accept="video/*" hidden />
      </label>

      <label class="upload-zone pink" for="bgVideoInput">
        <h4>🎮 Геймплей фон (низ)</h4>
        <p id="bgVideoName">Subway / паркур / свой MP4 (сейчас встроенный раннер)</p>
        <input type="file" id="bgVideoInput" accept="video/*" hidden />
      </label>

      <div class="control-group">
        <div class="control-label"><span>Режим экрана</span></div>
        <div class="chip-row" id="layoutChips">
          <div class="chip active" data-layout="split">50/50 Split</div>
          <div class="chip" data-layout="top70">70/30 Фокус</div>
          <div class="chip" data-layout="full">Полный 9:16</div>
        </div>
      </div>

      <div class="control-group">
        <div class="control-label">
          <span>Интенсивность бликов AE</span>
          <span class="val" id="flareVal">75%</span>
        </div>
        <input type="range" id="flareSlider" min="0" max="100" value="75" />
      </div>

      <div class="control-group">
        <div class="control-label">
          <span>Зум основного видео</span>
          <span class="val" id="zoomVal">105%</span>
        </div>
        <input type="range" id="zoomSlider" min="100" max="160" value="105" />
      </div>
    </section>

    <section class="stage-center">
      <div class="phone-frame">
        <canvas id="previewCanvas" width="540" height="960"></canvas>
      </div>

      <div class="timeline-bar glossy-box">
        <div class="playback-row">
          <button class="btn-gloss" id="playPauseBtn">⏸ Пауза</button>
          <span class="time-pill" id="timeDisplay">00:00.0 / 00:15.0</span>
          <button class="btn-gloss" id="resetBtn">↺ В начало</button>
        </div>
        <input type="range" id="seekSlider" min="0" max="1000" value="0" />
      </div>
    </section>

    <section class="panel glossy-box">
      <div class="panel-title"><span class="dot" style="background: var(--neon-pink); box-shadow: 0 0 12px var(--neon-pink);"></span> 2. Плашка и Субтитры</div>

      <div class="control-group">
        <div class="control-label"><span>Верхний цепляющий баннер</span></div>
        <input type="text" id="bannerText" value="ЭТОТ МОМЕНТ ВЗОРВАЛ ИНТЕРНЕТ 🔥" />
      </div>

      <div class="control-group">
        <div class="control-label"><span>Текст субтитров по центру</span></div>
        <textarea id="captionText" rows="2">СМОТРИ ДО КОНЦА, ЧТО ОН СДЕЛАЛ...</textarea>
      </div>

      <div class="control-group">
        <div class="control-label"><span>Стиль текста</span></div>
        <div class="chip-row" id="styleChips">
          <div class="chip active" data-style="neon">Неон Glow</div>
          <div class="chip" data-style="gold">Золото + Тень</div>
          <div class="chip" data-style="comic">Мульт Поп</div>
        </div>
      </div>

      <div class="control-group">
        <div class="control-label">
          <span>Размер субтитров</span>
          <span class="val" id="fontSizeVal">42px</span>
        </div>
        <input type="range" id="fontSizeSlider" min="26" max="64" value="42" />
      </div>

      <div class="control-group">
        <div class="control-label">
          <span>Длительность клипа (сек)</span>
          <span class="val" id="clipDurVal">15 сек</span>
        </div>
        <input type="range" id="clipDurSlider" min="5" max="60" value="15" />
      </div>
    </section>
  </main>

  <div class="status-toast" id="toast"></div>

  <video id="mainVideoEl" loop muted playsinline crossorigin="anonymous" style="display:none;"></video>
  <video id="bgVideoEl" loop muted playsinline crossorigin="anonymous" style="display:none;"></video>

  <script>
    const canvas = document.getElementById('previewCanvas');
    const ctx = canvas.getContext('2d');
    const mainVideo = document.getElementById('mainVideoEl');
    const bgVideo = document.getElementById('bgVideoEl');

    const state = {
      playing: true,
      hasMainVideo: false,
      hasBgVideo: false,
      layout: 'split',
      textStyle: 'neon',
      flareIntensity: 0.75,
      zoom: 1.05,
      fontSize: 42,
      clipDuration: 15,
      simTime: 0,
      lastFrame: performance.now(),
      banner: 'ЭТОТ МОМЕНТ ВЗОРВАЛ ИНТЕРНЕТ 🔥',
      caption: 'СМОТРИ ДО КОНЦА, ЧТО ОН СДЕЛАЛ...'
    };

    function showToast(msg) {
      const toast = document.getElementById('toast');
      toast.textContent = msg;
      toast.style.display = 'block';
      clearTimeout(toast._t);
      toast._t = setTimeout(() => { toast.style.display = 'none'; }, 3500);
    }

    document.getElementById('mainVideoInput').addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (!file) return;
      mainVideo.src = URL.createObjectURL(file);
      mainVideo.play();
      state.hasMainVideo = true;
      document.getElementById('mainVideoName').textContent = '✅ ' + file.name;
      showToast('Основное видео загружено!');
    });

    document.getElementById('bgVideoInput').addEventListener('change', (e) => {
      const file = e.target.files[0];
      if (!file) return;
      bgVideo.src = URL.createObjectURL(file);
      bgVideo.play();
      state.hasBgVideo = true;
      document.getElementById('bgVideoName').textContent = '✅ ' + file.name;
      showToast('Фоновый геймплей загружен!');
    });

    document.querySelectorAll('#layoutChips .chip').forEach(chip => {
      chip.addEventListener('click', () => {
        document.querySelectorAll('#layoutChips .chip').forEach(c => c.classList.remove('active'));
        chip.classList.add('active');
        state.layout = chip.dataset.layout;
      });
    });

    document.querySelectorAll('#styleChips .chip').forEach(chip => {
      chip.addEventListener('click', () => {
        document.querySelectorAll('#styleChips .chip').forEach(c => c.classList.remove('active'));
        chip.classList.add('active');
        state.textStyle = chip.dataset.style;
      });
    });

    document.getElementById('flareSlider').addEventListener('input', (e) => {
      state.flareIntensity = e.target.value / 100;
      document.getElementById('flareVal').textContent = e.target.value + '%';
    });

    document.getElementById('zoomSlider').addEventListener('input', (e) => {
      state.zoom = e.target.value / 100;
      document.getElementById('zoomVal').textContent = e.target.value + '%';
    });

    document.getElementById('fontSizeSlider').addEventListener('input', (e) => {
      state.fontSize = Number(e.target.value);
      document.getElementById('fontSizeVal').textContent = e.target.value + 'px';
    });

    document.getElementById('clipDurSlider').addEventListener('input', (e) => {
      state.clipDuration = Number(e.target.value);
      document.getElementById('clipDurVal').textContent = e.target.value + ' сек';
    });

    document.getElementById('bannerText').addEventListener('input', (e) => {
      state.banner = e.target.value;
    });

    document.getElementById('captionText').addEventListener('input', (e) => {
      state.caption = e.target.value;
    });

    document.getElementById('playPauseBtn').addEventListener('click', () => {
      state.playing = !state.playing;
      document.getElementById('playPauseBtn').textContent = state.playing ? '⏸ Пауза' : '▶ Пуск';
      if (state.playing) {
        if (state.hasMainVideo) mainVideo.play();
        if (state.hasBgVideo) bgVideo.play();
      } else {
        mainVideo.pause();
        bgVideo.pause();
      }
    });

    document.getElementById('resetBtn').addEventListener('click', () => {
      state.simTime = 0;
      if (state.hasMainVideo) mainVideo.currentTime = 0;
      if (state.hasBgVideo) bgVideo.currentTime = 0;
    });

    document.getElementById('demoModeBtn').addEventListener('click', () => {
      state.hasMainVideo = false;
      state.hasBgVideo = false;
      document.getElementById('mainVideoName').textContent = '✨ Включён демо-поток с бликами';
      document.getElementById('bgVideoName').textContent = '🎮 Встроенный неоновый раннер';
      showToast('Активирован глянцевый демо-режим!');
    });

    function drawVideoCover(video, x, y, w, h, zoom = 1) {
      const vw = video.videoWidth || 16;
      const vh = video.videoHeight || 9;
      const scale = Math.max(w / vw, h / vh) * zoom;
      const dw = vw * scale;
      const dh = vh * scale;
      const dx = x + (w - dw) / 2;
      const dy = y + (h - dh) / 2;
      ctx.save();
      ctx.beginPath();
      ctx.rect(x, y, w, h);
      ctx.clip();
      ctx.drawImage(video, dx, dy, dw, dh);
      ctx.restore();
    }

    function drawDemoMain(x, y, w, h, t) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(x, y, w, h);
      ctx.clip();

      const grad = ctx.createLinearGradient(x, y, x + w, y + h);
      grad.addColorStop(0, '#140c2e');
      grad.addColorStop(0.5, '#2b1055');
      grad.addColorStop(1, '#09192f');
      ctx.fillStyle = grad;
      ctx.fillRect(x, y, w, h);

      const cx = x + w / 2;
      const cy = y + h * 0.54;
      for (let i = 4; i >= 1; i--) {
        const r = 42 + i * 24 + Math.sin(t * 4 + i) * 8;
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.strokeStyle = i % 2 === 0 ? 'rgba(0, 245, 212, 0.45)' : 'rgba(255, 42, 133, 0.45)';
        ctx.lineWidth = 3;
        ctx.stroke();
      }

      ctx.fillStyle = '#ffffff';
      ctx.font = '900 22px Unbounded, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('DEMO STREAM 4K', cx, cy + 8);
      ctx.restore();
    }

    function drawBuiltInRunner(x, y, w, h, t) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(x, y, w, h);
      ctx.clip();

      const sky = ctx.createLinearGradient(x, y, x, y + h);
      sky.addColorStop(0, '#090d1f');
      sky.addColorStop(1, '#1c0f36');
      ctx.fillStyle = sky;
      ctx.fillRect(x, y, w, h);

      const horizonY = y + h * 0.22;
      const bottomY = y + h;
      ctx.fillStyle = '#11162b';
      ctx.beginPath();
      ctx.moveTo(x + w * 0.32, horizonY);
      ctx.lineTo(x + w * 0.68, horizonY);
      ctx.lineTo(x + w * 0.96, bottomY);
      ctx.lineTo(x + w * 0.04, bottomY);
      ctx.closePath();
      ctx.fill();

      ctx.strokeStyle = '#00f5d4';
      ctx.lineWidth = 3;
      [-0.12, 0, 0.12].forEach(offset => {
        ctx.beginPath();
        ctx.moveTo(x + w * (0.5 + offset * 0.6), horizonY);
        ctx.lineTo(x + w * (0.5 + offset * 2.4), bottomY);
        ctx.stroke();
      });

      const speed = (t * 240) % 40;
      ctx.strokeStyle = 'rgba(255, 42, 133, 0.45)';
      for (let py = horizonY + speed; py < bottomY; py += 40) {
        const ratio = (py - horizonY) / (bottomY - horizonY);
        const halfW = w * (0.18 + ratio * 0.28);
        ctx.beginPath();
        ctx.moveTo(x + w / 2 - halfW, py);
        ctx.lineTo(x + w / 2 + halfW, py);
        ctx.stroke();
      }

      const lane = Math.sin(t * 2.2) * (w * 0.22);
      const jump = Math.abs(Math.sin(t * 5)) * 34;
      const px = x + w / 2 + lane;
      const py = bottomY - 75 - jump;

      ctx.shadowColor = '#ff2a85';
      ctx.shadowBlur = 24;
      ctx.fillStyle = '#ff2a85';
      ctx.beginPath();
      ctx.arc(px, py, 22, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(px - 6, py - 6, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;

      ctx.restore();
    }

    function drawLensFlares(t) {
      if (state.flareIntensity <= 0.01) return;
      ctx.save();
      ctx.globalCompositeOperation = 'screen';
      ctx.globalAlpha = state.flareIntensity;

      const f1x = 120 + Math.sin(t * 1.1) * 90;
      const f1y = 190 + Math.cos(t * 0.8) * 60;
      const g1 = ctx.createRadialGradient(f1x, f1y, 5, f1x, f1y, 190);
      g1.addColorStop(0, 'rgba(255, 180, 230, 0.75)');
      g1.addColorStop(0.4, 'rgba(255, 42, 133, 0.35)');
      g1.addColorStop(1, 'rgba(255, 42, 133, 0)');
      ctx.fillStyle = g1;
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      const f2x = 420 + Math.cos(t * 0.9) * 80;
      const f2y = 740 + Math.sin(t * 1.2) * 70;
      const g2 = ctx.createRadialGradient(f2x, f2y, 5, f2x, f2y, 210);
      g2.addColorStop(0, 'rgba(200, 255, 250, 0.7)');
      g2.addColorStop(0.4, 'rgba(0, 245, 212, 0.3)');
      g2.addColorStop(1, 'rgba(0, 245, 212, 0)');
      ctx.fillStyle = g2;
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      const sweepX = ((t * 140) % 900) - 200;
      const sweep = ctx.createLinearGradient(sweepX, 0, sweepX + 180, 960);
      sweep.addColorStop(0, 'rgba(255,255,255,0)');
      sweep.addColorStop(0.5, 'rgba(255,255,255,0.16)');
      sweep.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.fillStyle = sweep;
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.restore();
    }

    function drawOverlays(t) {
      if (state.banner.trim()) {
        ctx.save();
        const bx = 34;
        const by = 38;
        const bw = canvas.width - 68;
        const bh = 68;

        ctx.shadowColor = 'rgba(0, 245, 212, 0.55)';
        ctx.shadowBlur = 22;
        const bGrad = ctx.createLinearGradient(bx, by, bx + bw, by + bh);
        bGrad.addColorStop(0, 'rgba(18, 22, 42, 0.9)');
        bGrad.addColorStop(1, 'rgba(42, 16, 66, 0.9)');
        ctx.fillStyle = bGrad;
        ctx.beginPath();
        ctx.roundRect(bx, by, bw, bh, 20);
        ctx.fill();

        ctx.strokeStyle = 'rgba(0, 245, 212, 0.7)';
        ctx.lineWidth = 2;
        ctx.stroke();

        ctx.shadowBlur = 0;
        ctx.fillStyle = '#ffffff';
        ctx.font = '800 20px Montserrat, sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(state.banner.slice(0, 36), canvas.width / 2, by + bh / 2);
        ctx.restore();
      }

      if (state.caption.trim()) {
        ctx.save();
        const bounce = 1 + Math.sin(t * 7) * 0.03;
        ctx.translate(canvas.width / 2, canvas.height * 0.5);
        ctx.scale(bounce, bounce);

        ctx.font = `900 ${state.fontSize}px Unbounded, sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';

        const words = state.caption.toUpperCase().split(' ');
        const lines = [];
        let cur = '';
        words.forEach(w => {
          if ((cur + ' ' + w).trim().length > 16) {
            lines.push(cur.trim());
            cur = w;
          } else {
            cur += ' ' + w;
          }
        });
        if (cur.trim()) lines.push(cur.trim());

        lines.forEach((line, idx) => {
          const ly = (idx - (lines.length - 1) / 2) * (state.fontSize * 1.22);
          ctx.lineWidth = 9;
          ctx.strokeStyle = '#05060b';
          ctx.strokeText(line, 0, ly);

          if (state.textStyle === 'neon') {
            ctx.shadowColor = '#00f5d4';
            ctx.shadowBlur = 24;
            ctx.fillStyle = '#ffffff';
          } else if (state.textStyle === 'gold') {
            ctx.shadowColor = '#ff9f1c';
            ctx.shadowBlur = 20;
            ctx.fillStyle = '#ffd166';
          } else {
            ctx.shadowColor = '#ff2a85';
            ctx.shadowBlur = 18;
            ctx.fillStyle = '#ff70a6';
          }
          ctx.fillText(line, 0, ly);
        });
        ctx.restore();
      }
    }

    function renderLoop(now) {
      const dt = (now - state.lastFrame) / 1000;
      state.lastFrame = now;

      if (state.playing) {
        state.simTime += dt;
        if (state.simTime > state.clipDuration) state.simTime = 0;
      }

      const t = state.simTime;
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      let topH = canvas.height * 0.5;
      if (state.layout === 'top70') topH = canvas.height * 0.68;
      if (state.layout === 'full') topH = canvas.height;

      if (state.hasMainVideo && mainVideo.readyState >= 2) {
        drawVideoCover(mainVideo, 0, 0, canvas.width, topH, state.zoom);
      } else {
        drawDemoMain(0, 0, canvas.width, topH, t);
      }

      if (state.layout !== 'full') {
        const botY = topH;
        const botH = canvas.height - topH;
        if (state.hasBgVideo && bgVideo.readyState >= 2) {
          drawVideoCover(bgVideo, 0, botY, canvas.width, botH, 1.02);
        } else {
          drawBuiltInRunner(0, botY, canvas.width, botH, t);
        }

        ctx.save();
        ctx.shadowColor = '#00f5d4';
        ctx.shadowBlur = 18;
        ctx.fillStyle = '#00f5d4';
        ctx.fillRect(0, botY - 2, canvas.width, 4);
        ctx.restore();
      }

      drawLensFlares(t);
      drawOverlays(t);

      document.getElementById('timeDisplay').textContent =
        `00:${t.toFixed(1).padStart(4, '0')} / 00:${state.clipDuration.toFixed(1).padStart(4, '0')}`;
      document.getElementById('seekSlider').value = Math.floor((t / state.clipDuration) * 1000);

      requestAnimationFrame(renderLoop);
    }

    document.getElementById('seekSlider').addEventListener('input', (e) => {
      state.simTime = (e.target.value / 1000) * state.clipDuration;
      if (state.hasMainVideo && mainVideo.duration) {
        mainVideo.currentTime = state.simTime % mainVideo.duration;
      }
    });

    document.getElementById('exportBtn').addEventListener('click', () => {
      const stream = canvas.captureStream(30);
      const recorder = new MediaRecorder(stream, { mimeType: 'video/webm' });
      const chunks = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };

      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: 'video/webm' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `vibe-clip-${Date.now()}.webm`;
        a.click();
        showToast('✅ Клип готов и скачан!');
      };

      state.simTime = 0;
      state.playing = true;
      recorder.start();
      showToast(`🎬 Идёт рендер клипа (${state.clipDuration} сек)...`);

      setTimeout(() => {
        if (recorder.state !== 'inactive') recorder.stop();
      }, state.clipDuration * 1000);
    });

    requestAnimationFrame(renderLoop);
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
    temp_dir = tempfile.mkdtemp(prefix="vibe_clipper_")
    index_path = os.path.join(temp_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(HTML_CONTENT)

    server, port = start_local_server(temp_dir)
    url = f"http://127.0.0.1:{port}/index.html"

    # 1. Пробуем нативное окно pywebview, если установлено
    try:
        import webview
        webview.create_window(
            "VIBE CLIPPER PRO - Студия нарезки Shorts / Reels / TikTok",
            url,
            width=1360,
            height=860,
            min_size=(1024, 720),
            background_color="#06070d",
        )
        webview.start()
        server.shutdown()
        return
    except Exception:
        pass

    # 2. Иначе запускаем отдельное окно приложения (--app) без вкладок и адресной строки
    browser = find_app_browser()
    profile_dir = tempfile.mkdtemp(prefix="vibe_app_profile_")
    if browser:
        proc = subprocess.Popen([
            browser,
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1360,860",
        ])
        try:
            while proc.poll() is None:
                time.sleep(0.5)
        finally:
            server.shutdown()
    else:
        import tkinter as tk
        root = tk.Tk()
        root.title("VIBE CLIPPER PRO")
        root.geometry("460x180")
        root.configure(bg="#06070d")
        tk.Label(
            root,
            text="VIBE CLIPPER PRO запущен",
            fg="#00f5d4",
            bg="#06070d",
            font=("Segoe UI", 14, "bold"),
        ).pack(pady=(24, 6))
        tk.Label(
            root,
            text=url,
            fg="#f8fafc",
            bg="#06070d",
            font=("Segoe UI", 10),
        ).pack(pady=4)
        tk.Button(
            root,
            text="Закрыть приложение",
            command=root.destroy,
            bg="#8b5cf6",
            fg="#ffffff",
            relief="flat",
            padx=16,
            pady=8,
        ).pack(pady=16)
        root.mainloop()
        server.shutdown()


if __name__ == "__main__":
    main()
