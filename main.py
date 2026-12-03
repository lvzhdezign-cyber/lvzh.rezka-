import os
import sys
import json
import glob
import time
import shutil
import random
import tempfile
import threading
import subprocess
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import tkinter as tk
from tkinter import filedialog
import numpy as np


def get_ffmpeg_paths():
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    candidates_ff = [
        os.path.join(base_dir, "ffmpeg.exe"),
        os.path.join(base_dir, "_internal", "ffmpeg.exe"),
        shutil.which("ffmpeg"),
    ]
    candidates_fp = [
        os.path.join(base_dir, "ffprobe.exe"),
        os.path.join(base_dir, "_internal", "ffprobe.exe"),
        shutil.which("ffprobe"),
    ]
    ff = next((p for p in candidates_ff if p and os.path.exists(p)), None)
    fp = next((p for p in candidates_fp if p and os.path.exists(p)), None)
    return ff, fp


def get_ytdlp_path():
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    candidates = [
        os.path.join(base_dir, "yt-dlp.exe"),
        os.path.join(base_dir, "_internal", "yt-dlp.exe"),
        shutil.which("yt-dlp"),
    ]
    return next((p for p in candidates if p and os.path.exists(p)), None)


def get_duration(video_path, ffprobe_bin):
    if not video_path or not ffprobe_bin:
        return 0.0
    cmd = [
        ffprobe_bin, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    try:
        return max(0.0, float(res.stdout.strip()))
    except Exception:
        return 0.0


def find_moments_energy(video_path, ffmpeg_bin, ffprobe_bin, clip_len=30, top_n=5, sensitivity=1.0, offset_sec=0.0):
    total_dur = get_duration(video_path, ffprobe_bin)
    if total_dur <= clip_len:
        return [0.0]

    cmd = [
        ffmpeg_bin, "-v", "error",
        "-i", video_path,
        "-vn", "-ac", "1", "-ar", "8000",
        "-f", "s16le", "-"
    ]
    proc = subprocess.run(cmd, capture_output=True, timeout=90)
    audio = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32)

    sr = 8000
    total_secs = int(len(audio) // sr)
    if total_secs <= clip_len:
        return [0.0]

    sec_energy = np.array([
        np.mean(np.abs(audio[i * sr:(i + 1) * sr]))
        for i in range(total_secs)
    ])

    if sensitivity != 1.0:
        sec_energy = np.power(np.maximum(sec_energy, 1e-5), sensitivity)

    scores = []
    max_start = max(1, total_secs - clip_len)
    for start in range(0, max_start):
        score = float(np.mean(sec_energy[start:start + clip_len]))
        scores.append((score, start))
    scores.sort(reverse=True, key=lambda x: x[0])

    picked = []
    min_gap = max(5, int(clip_len * 0.85))
    for _, st in scores:
        adj = max(0.0, min(float(total_dur - clip_len), float(st) + float(offset_sec)))
        if all(abs(adj - p) >= min_gap for p in picked):
            picked.append(round(adj, 2))
        if len(picked) >= top_n:
            break

    picked.sort()
    return picked if picked else [0.0]


def find_moments_even(video_path, ffprobe_bin, clip_len=30, top_n=5, offset_sec=0.0):
    total_dur = get_duration(video_path, ffprobe_bin)
    if total_dur <= clip_len or top_n <= 1:
        return [0.0]
    max_start = max(0.0, total_dur - clip_len)
    step = max_start / (top_n - 1)
    arr = []
    for i in range(top_n):
        val = max(0.0, min(max_start, i * step + float(offset_sec)))
        arr.append(round(val, 2))
    return arr


def find_app_browser():
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        shutil.which("msedge"),
        shutil.which("chrome"),
    ]
    for exe in candidates:
        if exe and os.path.exists(exe):
            return exe
    return None


def open_app_window(url, profile_dir):
    browser = find_app_browser()
    if browser:
        os.makedirs(profile_dir, exist_ok=True)
        cmd = [
            browser,
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--window-size=1360,860",
            "--disable-features=TranslateUI",
        ]
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    import webbrowser
    webbrowser.open(url)
    return False


HTML_AE_STUDIO = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>AE CUT // Vertical Motion & Shorts Studio</title>
<style>
  :root {
    --bg: #080a0f;
    --panel: #10131c;
    --panel-2: #161b28;
    --line: rgba(255,255,255,0.08);
    --line-hi: rgba(114, 137, 255, 0.36);
    --text: #eef2ff;
    --muted: #8b95b0;
    --ae-blue: #4f7cff;
    --ae-violet: #9b6bff;
    --ae-cyan: #22d3ee;
    --ae-green: #22c55e;
    --ae-amber: #f59e0b;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: 'Segoe UI', Inter, -apple-system, Arial, sans-serif;
    min-height: 100vh;
    overflow-x: hidden;
    position: relative;
  }

  /* Блики и свечение в стиле After Effects */
  .flare-a {
    position: fixed; top: -180px; left: -140px; width: 560px; height: 560px;
    background: radial-gradient(circle, rgba(79,124,255,0.24), transparent 70%);
    filter: blur(28px); pointer-events: none; z-index: 0;
    animation: flareMoveA 10s ease-in-out infinite alternate;
  }
  .flare-b {
    position: fixed; top: 15%; right: -180px; width: 520px; height: 520px;
    background: radial-gradient(circle, rgba(155,107,255,0.20), transparent 70%);
    filter: blur(32px); pointer-events: none; z-index: 0;
    animation: flareMoveB 12s ease-in-out infinite alternate;
  }
  .flare-c {
    position: fixed; bottom: -220px; left: 25%; width: 640px; height: 420px;
    background: radial-gradient(circle, rgba(34,211,238,0.14), transparent 72%);
    filter: blur(34px); pointer-events: none; z-index: 0;
  }
  @keyframes flareMoveA {
    0% { transform: translate(0, 0) scale(1); }
    100% { transform: translate(45px, 30px) scale(1.08); }
  }
  @keyframes flareMoveB {
    0% { transform: translate(0, 0) scale(1); }
    100% { transform: translate(-40px, -35px) scale(1.06); }
  }

  .app-shell {
    position: relative; z-index: 1;
    max-width: 1380px; margin: 0 auto; padding: 14px 20px 88px;
  }

  /* Верхняя панель в духе After Effects */
  .ae-header {
    display: flex; align-items: center; justify-content: space-between;
    background: rgba(16, 19, 28, 0.88); backdrop-filter: blur(16px);
    border: 1px solid var(--line); border-radius: 14px;
    padding: 10px 16px; margin-bottom: 14px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.45);
  }
  .ae-brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 16px; letter-spacing: 0.4px; }
  .ae-badge {
    background: linear-gradient(135deg, var(--ae-blue), var(--ae-violet));
    color: #fff; font-weight: 900; font-size: 12px; padding: 5px 9px; border-radius: 8px;
    box-shadow: 0 0 18px rgba(79,124,255,0.45);
  }
  .top-tabs { display: flex; gap: 6px; }
  .top-tab {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 6px 13px; border-radius: 9px; font-size: 12px; font-weight: 600; cursor: pointer;
    transition: 0.18s;
  }
  .top-tab:hover { color: var(--text); background: rgba(255,255,255,0.04); }
  .top-tab.active {
    color: #fff; background: rgba(79,124,255,0.18); border-color: rgba(79,124,255,0.45);
  }
  .status-chip {
    font-size: 12px; font-weight: 600; padding: 6px 12px; border-radius: 999px;
    background: rgba(255,255,255,0.05); border: 1px solid var(--line); color: var(--ae-cyan);
  }

  /* Рабочее пространство: слева панели настроек, справа композиция 9:16 + таймлайн + лог */
  .workspace {
    display: grid; grid-template-columns: 1.35fr 1fr; gap: 14px;
  }
  @media (max-width: 1020px) { .workspace { grid-template-columns: 1fr; } }

  .panel {
    background: linear-gradient(180deg, rgba(22, 27, 40, 0.82), rgba(13, 16, 24, 0.92));
    backdrop-filter: blur(14px);
    border: 1px solid var(--line); border-radius: 16px;
    padding: 14px 16px; margin-bottom: 12px;
    box-shadow: 0 12px 32px rgba(0,0,0,0.42);
    transition: border-color 0.2s;
  }
  .panel:hover { border-color: var(--line-hi); }
  .panel-head {
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 10px; padding-bottom: 8px; border-bottom: 1px solid var(--line);
  }
  .panel-title { font-size: 13px; font-weight: 700; letter-spacing: 0.3px; color: #f8fafc; }
  .panel-tag { font-size: 11px; color: var(--muted); }

  .tab-view { display: none; animation: fadeIn 0.22s ease; }
  .tab-view.active { display: block; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

  .field-row { display: flex; gap: 8px; margin-bottom: 8px; }
  input[type="text"], input[type="number"], select {
    width: 100%; background: #090c14; border: 1px solid var(--line);
    color: var(--text); border-radius: 10px; padding: 8px 11px; font-size: 12.5px; outline: none;
    transition: border-color 0.18s, box-shadow 0.18s;
  }
  input:focus, select:focus {
    border-color: var(--ae-blue); box-shadow: 0 0 0 2px rgba(79,124,255,0.18);
  }

  .btn {
    background: var(--panel-2); border: 1px solid var(--line); color: var(--text);
    padding: 8px 12px; border-radius: 10px; font-size: 12px; font-weight: 600;
    cursor: pointer; white-space: nowrap; transition: 0.16s;
  }
  .btn:hover { background: #20273b; border-color: rgba(255,255,255,0.18); }
  .btn-accent {
    background: linear-gradient(135deg, var(--ae-blue), var(--ae-violet));
    border: none; color: #fff; font-weight: 700;
  }
  .btn-render {
    width: 100%; padding: 12px 16px; border: none; border-radius: 12px;
    background: linear-gradient(135deg, var(--ae-blue), var(--ae-violet) 60%, var(--ae-cyan));
    color: #fff; font-size: 14px; font-weight: 800; letter-spacing: 0.5px;
    cursor: pointer; box-shadow: 0 8px 26px rgba(79,124,255,0.42);
    transition: transform 0.14s, filter 0.18s;
  }
  .btn-render:hover { filter: brightness(1.08); transform: translateY(-1px); }

  .grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-bottom: 8px; }
  .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 8px; }
  .grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 8px; }
  label.lbl { display: block; font-size: 11px; color: var(--muted); margin-bottom: 4px; font-weight: 600; }

  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
  .chip {
    padding: 5px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 600;
    background: var(--panel-2); border: 1px solid var(--line); color: var(--muted); cursor: pointer;
  }
  .chip.active { background: var(--ae-blue); color: #fff; border-color: transparent; }

  .check-line {
    display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text);
    padding: 6px 8px; background: rgba(255,255,255,0.025); border: 1px solid var(--line);
    border-radius: 9px; cursor: pointer;
  }
  .check-line input { width: auto; margin: 0; }

  /* Композиция 9:16 с реальными кадрами и слоями */
  .comp-stage {
    width: 234px; height: 416px; margin: 0 auto 10px; border-radius: 18px;
    border: 1.5px solid rgba(114, 137, 255, 0.45);
    overflow: hidden; position: relative; background: #05070c;
    box-shadow: 0 18px 42px rgba(0,0,0,0.65), 0 0 28px rgba(79,124,255,0.16);
  }
  .layer-top {
    width: 100%; height: 50%; position: relative; overflow: hidden;
    background: linear-gradient(180deg, #161e31, #0d121d);
    display: flex; align-items: center; justify-content: center;
  }
  .layer-top img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .layer-bot {
    width: 100%; flex: 1; position: relative; overflow: hidden;
    background: linear-gradient(180deg, #0b101b, #141024);
    display: flex; align-items: center; justify-content: center;
  }
  .layer-bot img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .layer-ph {
    position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
    text-align: center; padding: 8px; font-size: 11px; font-weight: 700; color: rgba(226,232,240,0.75);
    pointer-events: none;
  }
  .layer-banner {
    position: absolute; left: 50%; transform: translateX(-50%);
    background: linear-gradient(90deg, var(--ae-blue), var(--ae-violet));
    color: #fff; font-weight: 800; font-size: 10.5px;
    padding: 4px 12px; border-radius: 999px; z-index: 4;
    box-shadow: 0 6px 18px rgba(0,0,0,0.6); white-space: nowrap;
  }
  .layer-hook {
    position: absolute; top: 8px; left: 50%; transform: translateX(-50%);
    background: rgba(8,10,15,0.78); border: 1px solid rgba(255,255,255,0.16);
    color: #fff; font-weight: 800; font-size: 10px; padding: 3px 9px; border-radius: 7px;
    z-index: 4; max-width: 92%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .layer-sub {
    position: absolute; bottom: 10px; left: 50%; transform: translateX(-50%);
    background: rgba(8,10,15,0.82); border: 1px solid rgba(34,211,238,0.35);
    color: var(--ae-cyan); font-weight: 700; font-size: 10px; padding: 3px 9px; border-radius: 7px;
    z-index: 4; max-width: 92%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .safe-guides {
    position: absolute; inset: 0; pointer-events: none; z-index: 5;
    border: 1px dashed rgba(34, 211, 238, 0.35); display: none;
  }
  .safe-guides.on { display: block; }

  /* Таймлайн-полоса */
  .timeline-bar {
    background: #090c14; border: 1px solid var(--line); border-radius: 10px;
    padding: 8px 10px; margin-bottom: 10px;
  }
  .prog-track {
    height: 7px; border-radius: 999px; background: rgba(255,255,255,0.08);
    overflow: hidden; margin-top: 6px;
  }
  .prog-fill {
    height: 100%; width: 0%;
    background: linear-gradient(90deg, var(--ae-blue), var(--ae-cyan));
    transition: width 0.25s ease;
  }

  .log-box {
    background: #070910; border: 1px solid var(--line); border-radius: 10px;
    padding: 8px 10px; height: 145px; overflow-y: auto;
    font-family: Consolas, monospace; font-size: 11px; color: #cbd5e1; line-height: 1.42;
  }

  /* Нижний док */
  .bottom-dock {
    position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%);
    background: rgba(13, 16, 25, 0.92); backdrop-filter: blur(18px);
    border: 1px solid rgba(255,255,255,0.12); border-radius: 16px;
    padding: 5px 8px; display: flex; gap: 4px; z-index: 30;
    box-shadow: 0 14px 36px rgba(0,0,0,0.65);
  }
  .dock-item {
    background: transparent; border: none; color: var(--muted);
    padding: 7px 14px; border-radius: 11px; font-size: 12px; font-weight: 700; cursor: pointer;
  }
  .dock-item.active { background: rgba(79,124,255,0.22); color: #fff; }
</style>
</head>
<body>
  <div class="flare-a"></div>
  <div class="flare-b"></div>
  <div class="flare-c"></div>

  <div class="app-shell">
    <div class="ae-header">
      <div class="ae-brand">
        <span class="ae-badge">AE</span>
        <span>MOTION CUT STUDIO <span style="color:var(--muted);font-weight:500;font-size:12px;">// 9:16 Vertical Pipeline</span></span>
      </div>
      <div class="top-tabs">
        <button class="top-tab active" data-tab="tab_main" onclick="switchTab('tab_main')">Композиция</button>
        <button class="top-tab" data-tab="tab_text" onclick="switchTab('tab_text')">Титры и баннер</button>
        <button class="top-tab" data-tab="tab_render" onclick="switchTab('tab_render')">Рендер и звук</button>
      </div>
      <div class="status-chip" id="statusChip">Готово</div>
    </div>

    <div class="workspace">
      <div>
        <!-- ВКЛАДКА 1: КОМПОЗИЦИЯ -->
        <div class="tab-view active" id="tab_main">
          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Источник и папки</span>
              <span class="panel-tag">Ссылка или локальный файл</span>
            </div>

            <div class="field-row">
              <input type="text" id="videoSrc" placeholder="Вставь ссылку (YouTube / Shorts / видео) или путь к файлу...">
              <button class="btn btn-accent" onclick="loadPreviewFromSource()">Показать кадр</button>
              <button class="btn" onclick="pick('video')">Файл</button>
            </div>

            <div class="field-row">
              <input type="text" id="bgFolder" placeholder="Папка с нижними фоновыми видео (.mp4, .mov, .mkv)...">
              <button class="btn" onclick="pick('bg')">Фоны</button>
            </div>

            <div class="field-row">
              <input type="text" id="bannerPath" placeholder="Баннер (.png / .jpg / .webp) — логотип, плашка или промо...">
              <button class="btn" onclick="pick('banner')">Баннер</button>
            </div>

            <div class="field-row">
              <input type="text" id="outFolder" placeholder="Папка сохранения готовых вертикальных роликов...">
              <button class="btn" onclick="pick('out')">Папка</button>
            </div>
          </div>

          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Нарезка и нижний фон</span>
              <span class="panel-tag" id="bgCatLabel">Категория: Все</span>
            </div>

            <div class="chips" id="catChips">
              <div class="chip active" onclick="pickCat(this, 'Все')">Все</div>
              <div class="chip" onclick="pickCat(this, 'Залипательное')">Залипательное</div>
              <div class="chip" onclick="pickCat(this, 'GTA')">GTA</div>
              <div class="chip" onclick="pickCat(this, 'Minecraft')">Minecraft</div>
              <div class="chip" onclick="pickCat(this, 'Subway')">Subway</div>
              <div class="chip" onclick="pickCat(this, 'Неон')">Неон</div>
            </div>

            <div class="grid-4">
              <div>
                <label class="lbl">Длина клипа (сек)</label>
                <input type="number" id="clipLen" value="30" min="5" max="180">
              </div>
              <div>
                <label class="lbl">Кол-во клипов</label>
                <input type="number" id="clipCount" value="5" min="1" max="30">
              </div>
              <div>
                <label class="lbl">Доля фона снизу</label>
                <select id="bgShare" onchange="syncComp()">
                  <option value="0.5" selected>50% (половина)</option>
                  <option value="0.6">60% фон</option>
                  <option value="0.7">70% фон</option>
                  <option value="0.35">35% фон</option>
                </select>
              </div>
              <div>
                <label class="lbl">Поиск моментов</label>
                <select id="momentMode">
                  <option value="loud" selected>По громкости</option>
                  <option value="even">Равномерно</option>
                  <option value="manual">Свои таймкоды</option>
                </select>
              </div>
            </div>

            <div class="grid-3">
              <div>
                <label class="lbl">Свои таймкоды (сек)</label>
                <input type="text" id="customTimes" placeholder="Например: 15, 65, 140">
              </div>
              <div>
                <label class="lbl">Чувствительность пиков</label>
                <input type="number" id="sensitivity" value="1.0" min="0.4" max="2.5" step="0.1">
              </div>
              <div>
                <label class="lbl">Сдвиг старта (сек)</label>
                <input type="number" id="offsetSec" value="0" min="-10" max="10" step="1">
              </div>
            </div>

            <div class="grid-3">
              <label class="check-line"><input type="checkbox" id="muteBg" checked> Заглушить звук фона</label>
              <label class="check-line"><input type="checkbox" id="mirrorBg"> Отзеркалить фон</label>
              <label class="check-line"><input type="checkbox" id="openOut" checked> Открыть папку после</label>
            </div>
          </div>
        </div>

        <!-- ВКЛАДКА 2: ТИТРЫ И БАННЕР -->
        <div class="tab-view" id="tab_text">
          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Баннер, хук-заголовок и титры</span>
              <span class="panel-tag">Стили и безопасные зоны</span>
            </div>

            <div class="grid-3">
              <div>
                <label class="lbl">Позиция баннера</label>
                <select id="bannerPos" onchange="syncComp()">
                  <option value="center" selected>На стыке видео и фона</option>
                  <option value="top">Сверху</option>
                  <option value="bottom">Снизу</option>
                </select>
              </div>
              <div>
                <label class="lbl">Ширина баннера (%)</label>
                <input type="number" id="bannerScale" value="65" min="20" max="100" onchange="syncComp()">
              </div>
              <div>
                <label class="lbl">Прозрачность баннера</label>
                <input type="number" id="bannerAlpha" value="1.0" min="0.1" max="1.0" step="0.1">
              </div>
            </div>

            <div class="grid-2">
              <div>
                <label class="lbl">Верхний хук / заголовок (превью)</label>
                <input type="text" id="hookText" value="МОМЕНТ ИЗ ЭФИРА" oninput="syncComp()">
              </div>
              <div>
                <label class="lbl">Нижний титр / подпись (превью)</label>
                <input type="text" id="subText" value="ПОДПИШИСЬ • ЕЖЕДНЕВНЫЕ НАРЕЗКИ" oninput="syncComp()">
              </div>
            </div>

            <div class="grid-3">
              <label class="check-line"><input type="checkbox" id="showHook" checked onchange="syncComp()"> Показать хук сверху</label>
              <label class="check-line"><input type="checkbox" id="showSub" checked onchange="syncComp()"> Показать титр снизу</label>
              <label class="check-line"><input type="checkbox" id="safeGuides" onchange="syncComp()"> Сетка безопасных зон</label>
            </div>
          </div>
        </div>

        <!-- ВКЛАДКА 3: РЕНДЕР И ЗВУК -->
        <div class="tab-view" id="tab_render">
          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Качество видео, FPS и аудио</span>
              <span class="panel-tag">H.264 + AAC</span>
            </div>

            <div class="grid-3">
              <div>
                <label class="lbl">Разрешение кадра</label>
                <select id="resPreset">
                  <option value="1080x1920" selected>1080×1920 (Full HD)</option>
                  <option value="720x1280">720×1280 (HD)</option>
                  <option value="540x960">540×960 (Быстро)</option>
                </select>
              </div>
              <div>
                <label class="lbl">Частота кадров (FPS)</label>
                <select id="fpsVal">
                  <option value="30" selected>30 FPS</option>
                  <option value="60">60 FPS</option>
                  <option value="24">24 FPS</option>
                </select>
              </div>
              <div>
                <label class="lbl">Качество CRF (меньше = чётче)</label>
                <input type="number" id="crfVal" value="20" min="15" max="30">
              </div>
            </div>

            <div class="grid-3">
              <div>
                <label class="lbl">Пресет кодировщика</label>
                <select id="x264Preset">
                  <option value="veryfast" selected>veryfast (баланс)</option>
                  <option value="ultrafast">ultrafast (макс. скорость)</option>
                  <option value="fast">fast</option>
                  <option value="medium">medium (качество)</option>
                </select>
              </div>
              <div>
                <label class="lbl">Битрейт звука</label>
                <select id="audioBitrate">
                  <option value="192k" selected>192 kbps</option>
                  <option value="128k">128 kbps</option>
                  <option value="256k">256 kbps</option>
                </select>
              </div>
              <div>
                <label class="lbl">Префикс файлов</label>
                <input type="text" id="filePrefix" value="ae_short">
              </div>
            </div>
          </div>
        </div>

        <button class="btn-render" id="renderBtn" onclick="startRender()">▶ НАРЕЗАТЬ РОЛИКИ 9:16</button>
      </div>

      <!-- ПРАВАЯ КОЛОНКА: КОМПОЗИЦИЯ 9:16 + ТАЙМЛАЙН + ЛОГ -->
      <div>
        <div class="panel">
          <div class="panel-head">
            <span class="panel-title">Композиция 9:16</span>
            <span class="panel-tag" id="compInfo">50% верх / 50% низ</span>
          </div>

          <div class="comp-stage" id="compStage">
            <div class="layer-top" id="layerTop">
              <img id="imgTop" src="" alt="" style="display:none;">
              <div class="layer-ph" id="phTop">ВИДЕО СВЕРХУ<br>Вставь ссылку и нажми «Показать кадр»</div>
            </div>
            <div class="layer-bot" id="layerBot">
              <img id="imgBot" src="" alt="" style="display:none;">
              <div class="layer-ph" id="phBot">НИЖНИЙ ФОН<br>Выбери папку с видео</div>
            </div>
            <div class="layer-hook" id="layerHook">МОМЕНТ ИЗ ЭФИРА</div>
            <div class="layer-banner" id="layerBanner">БАННЕР</div>
            <div class="layer-sub" id="layerSub">ПОДПИШИСЬ • ЕЖЕДНЕВНЫЕ НАРЕЗКИ</div>
            <div class="safe-guides" id="safeGuidesBox"></div>
          </div>

          <div class="timeline-bar">
            <div style="display:flex;justify-content:space-between;font-size:12px;">
              <span id="stageLabel" style="font-weight:700;">Ожидание запуска</span>
              <span id="pctLabel" style="color:var(--ae-cyan);font-weight:800;">0%</span>
            </div>
            <div class="prog-track"><div class="prog-fill" id="progFill"></div></div>
          </div>
        </div>

        <div class="panel">
          <div class="panel-head">
            <span class="panel-title">Консоль рендера</span>
            <button class="btn" style="padding:4px 9px;font-size:11px;" onclick="clearLog()">Очистить</button>
          </div>
          <div class="log-box" id="logBox"></div>
        </div>
      </div>
    </div>
  </div>

  <div class="bottom-dock">
    <button class="dock-item active" onclick="switchTab('tab_main', this)">Композиция</button>
    <button class="dock-item" onclick="switchTab('tab_text', this)">Титры и баннер</button>
    <button class="dock-item" onclick="switchTab('tab_render', this)">Рендер и звук</button>
  </div>

<script>
  let selectedCat = "Все";

  function appendLog(msg) {
    const el = document.getElementById("logBox");
    el.innerHTML += msg + "<br>";
    el.scrollTop = el.scrollHeight;
  }

  function clearLog() {
    document.getElementById("logBox").innerHTML = "";
  }

  function switchTab(tabId, dockEl) {
    document.querySelectorAll(".tab-view").forEach(v => v.classList.remove("active"));
    document.getElementById(tabId).classList.add("active");
    document.querySelectorAll(".top-tab").forEach(t => t.classList.toggle("active", t.dataset.tab === tabId));
    if (dockEl) {
      document.querySelectorAll(".dock-item").forEach(d => d.classList.remove("active"));
      dockEl.classList.add("active");
    }
  }

  function pickCat(el, cat) {
    document.querySelectorAll("#catChips .chip").forEach(c => c.classList.remove("active"));
    el.classList.add("active");
    selectedCat = cat;
    document.getElementById("bgCatLabel").innerText = "Категория: " + cat;
    appendLog("Выбрана категория фонов: " + cat);
  }

  function syncComp() {
    const share = parseFloat(document.getElementById("bgShare").value || "0.5");
    const topPct = Math.round((1 - share) * 100);
    const botPct = Math.round(share * 100);

    document.getElementById("layerTop").style.height = topPct + "%";
    document.getElementById("compInfo").innerText = `${topPct}% верх / ${botPct}% низ`;

    const pos = document.getElementById("bannerPos").value;
    const scale = parseInt(document.getElementById("bannerScale").value || "65", 10);
    const bnr = document.getElementById("layerBanner");
    bnr.style.maxWidth = Math.min(94, Math.max(25, scale)) + "%";

    if (pos === "top") {
      bnr.style.top = "38px";
      bnr.style.bottom = "auto";
    } else if (pos === "bottom") {
      bnr.style.top = "auto";
      bnr.style.bottom = "38px";
    } else {
      bnr.style.top = (topPct * 4.16 - 12) + "px";
      bnr.style.bottom = "auto";
    }

    const hook = document.getElementById("layerHook");
    hook.style.display = document.getElementById("showHook").checked ? "block" : "none";
    hook.innerText = document.getElementById("hookText").value || "ЗАГОЛОВОК";

    const sub = document.getElementById("layerSub");
    sub.style.display = document.getElementById("showSub").checked ? "block" : "none";
    sub.innerText = document.getElementById("subText").value || "ТИТР";

    document.getElementById("safeGuidesBox").classList.toggle("on", document.getElementById("safeGuides").checked);
  }

  async function pick(kind) {
    const r = await fetch("/api/pick?kind=" + encodeURIComponent(kind));
    const data = await r.json();
    if (!data.path) return;
    if (kind === "video") {
      document.getElementById("videoSrc").value = data.path;
      loadPreviewFromSource();
    } else if (kind === "bg") {
      document.getElementById("bgFolder").value = data.path;
      loadPreviewFromSource();
    } else if (kind === "banner") {
      document.getElementById("bannerPath").value = data.path;
    } else if (kind === "out") {
      document.getElementById("outFolder").value = data.path;
    }
  }

  async function loadPreviewFromSource() {
    const src = document.getElementById("videoSrc").value.trim();
    const bg = document.getElementById("bgFolder").value.trim();
    appendLog("Загружаю кадр превью...");
    await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ videoSrc: src, bgFolder: bg })
    });
  }

  function collectConfig() {
    return {
      videoSrc: document.getElementById("videoSrc").value.trim(),
      bgFolder: document.getElementById("bgFolder").value.trim(),
      bannerPath: document.getElementById("bannerPath").value.trim(),
      outFolder: document.getElementById("outFolder").value.trim(),
      bgCat: selectedCat,
      clipLen: parseInt(document.getElementById("clipLen").value || "30", 10),
      clipCount: parseInt(document.getElementById("clipCount").value || "5", 10),
      bgShare: parseFloat(document.getElementById("bgShare").value || "0.5"),
      momentMode: document.getElementById("momentMode").value,
      customTimes: document.getElementById("customTimes").value.trim(),
      sensitivity: parseFloat(document.getElementById("sensitivity").value || "1.0"),
      offsetSec: parseFloat(document.getElementById("offsetSec").value || "0"),
      muteBg: document.getElementById("muteBg").checked,
      mirrorBg: document.getElementById("mirrorBg").checked,
      openOut: document.getElementById("openOut").checked,
      bannerPos: document.getElementById("bannerPos").value,
      bannerScale: parseInt(document.getElementById("bannerScale").value || "65", 10),
      bannerAlpha: parseFloat(document.getElementById("bannerAlpha").value || "1.0"),
      resPreset: document.getElementById("resPreset").value,
      fpsVal: parseInt(document.getElementById("fpsVal").value || "30", 10),
      crfVal: parseInt(document.getElementById("crfVal").value || "20", 10),
      x264Preset: document.getElementById("x264Preset").value,
      audioBitrate: document.getElementById("audioBitrate").value,
      filePrefix: document.getElementById("filePrefix").value.trim() || "ae_short"
    };
  }

  async function startRender() {
    const cfg = collectConfig();
    await fetch("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cfg)
    });
  }

  async function poll() {
    try {
      const r = await fetch("/api/state");
      const s = await r.json();
      document.getElementById("statusChip").innerText = s.status;
      document.getElementById("stageLabel").innerText = s.stage;
      document.getElementById("pctLabel").innerText = s.pct + "%";
      document.getElementById("progFill").style.width = s.pct + "%";

      if (s.topImg) {
        const it = document.getElementById("imgTop");
        it.src = "/preview_top.jpg?t=" + s.topImg;
        it.style.display = "block";
        document.getElementById("phTop").style.display = "none";
      }
      if (s.botImg) {
        const ib = document.getElementById("imgBot");
        ib.src = "/preview_bot.jpg?t=" + s.botImg;
        ib.style.display = "block";
        document.getElementById("phBot").style.display = "none";
      }

      if (s.logs && s.logs.length) {
        document.getElementById("logBox").innerHTML = s.logs.join("<br>");
      }
    } catch (e) {}
  }

  window.addEventListener("DOMContentLoaded", async () => {
    syncComp();
    const r = await fetch("/api/state");
    const s = await r.json();
    if (s.outFolder && !document.getElementById("outFolder").value) {
      document.getElementById("outFolder").value = s.outFolder;
    }
    setInterval(poll, 550);
  });
</script>
</body>
</html>
"""


class StudioState:
    def __init__(self, tk_root, temp_dir):
        self.tk_root = tk_root
        self.temp_dir = temp_dir
        self.status = "Готово"
        self.stage = "Ожидание запуска"
        self.pct = 0
        self.logs = []
        self.out_folder = os.path.join(os.path.expanduser("~"), "Desktop", "AE_Vertical_Clips")
        self.top_img_ver = ""
        self.bot_img_ver = ""
        self.running = False

    def log(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.logs.append(f"[{ts}] {msg}")

    def to_dict(self):
        return {
            "status": self.status,
            "stage": self.stage,
            "pct": self.pct,
            "logs": self.logs[-160:],
            "outFolder": self.out_folder,
            "topImg": self.top_img_ver,
            "botImg": self.bot_img_ver,
        }


def resolve_video_source(state: StudioState, raw_src: str):
    src = (raw_src or "").strip()
    if not src:
        return None
    if os.path.exists(src):
        return src
    if src.startswith("http://") or src.startswith("https://"):
        ytdlp = get_ytdlp_path()
        ff, _ = get_ffmpeg_paths()
        if ytdlp:
            state.log("Получаю ссылку потока через yt-dlp...")
            res = subprocess.run(
                [ytdlp, "-g", "-f", "best[ext=mp4]/best", "--no-warnings", src],
                capture_output=True, text=True, timeout=35
            )
            if res.returncode == 0 and res.stdout.strip():
                stream_url = res.stdout.strip().splitlines()[0]
                state.log("Поток получен успешно.")
                return stream_url
            else:
                # Запасной путь: пробуем скачать короткий/исходный mp4 во временную папку
                state.log("Пробую скачать ролик через yt-dlp...")
                dl_out = os.path.join(state.temp_dir, "downloaded_src.mp4")
                cmd_dl = [ytdlp, "-f", "best[ext=mp4]/best", "--no-warnings", "-o", dl_out, src]
                if ff:
                    cmd_dl.extend(["--ffmpeg-location", os.path.dirname(ff)])
                r2 = subprocess.run(cmd_dl, capture_output=True, text=True, timeout=180)
                if os.path.exists(dl_out) and os.path.getsize(dl_out) > 1024:
                    return dl_out
                err_txt = (r2.stderr or res.stderr or "").strip().splitlines()
                if err_txt:
                    state.log(f"[yt-dlp] {err_txt[-1]}")
        else:
            state.log("[Предупреждение] yt-dlp не найден — пробую открыть ссылку напрямую через FFmpeg.")
        return src
    return None


def capture_frame_jpg(media_ref, out_jpg, ff_bin, w=480, h=480, seek=5.0):
    if not media_ref or not ff_bin:
        return False
    cmd = [
        ff_bin, "-y",
        "-ss", str(max(0.0, seek)),
        "-i", media_ref,
        "-frames:v", "1",
        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
        "-q:v", "3",
        out_jpg
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25)
    return os.path.exists(out_jpg) and os.path.getsize(out_jpg) > 500


def update_previews_worker(state: StudioState, raw_src: str, bg_folder: str):
    ff, _ = get_ffmpeg_paths()
    if not ff:
        state.log("[Ошибка] Не найден ffmpeg.exe.")
        return

    if raw_src:
        ref = resolve_video_source(state, raw_src)
        top_path = os.path.join(state.temp_dir, "preview_top.jpg")
        ok = capture_frame_jpg(ref, top_path, ff, w=480, h=480, seek=6.0) or capture_frame_jpg(ref, top_path, ff, w=480, h=480, seek=0.0)
        if ok:
            state.top_img_ver = str(time.time())
            state.log("Кадр верхнего видео обновлён.")
        else:
            state.log("Не удалось вытащить кадр из источника — проверь ссылку или файл.")

    if bg_folder and os.path.isdir(bg_folder):
        bgs = (
            glob.glob(os.path.join(bg_folder, "*.mp4"))
            + glob.glob(os.path.join(bg_folder, "*.mov"))
            + glob.glob(os.path.join(bg_folder, "*.mkv"))
        )
        if bgs:
            bot_path = os.path.join(state.temp_dir, "preview_bot.jpg")
            if capture_frame_jpg(random.choice(bgs), bot_path, ff, w=480, h=480, seek=2.0):
                state.bot_img_ver = str(time.time())
                state.log("Кадр нижнего фона обновлён.")


def run_render_worker(state: StudioState, cfg: dict):
    if state.running:
        state.log("Задача уже выполняется.")
        return
    state.running = True
    try:
        state.status = "Рендер"
        state.pct = 5
        state.stage = "Проверка источников..."

        raw_src = cfg.get("videoSrc", "").strip()
        bg_dir = cfg.get("bgFolder", "").strip()
        out_dir = cfg.get("outFolder", "").strip() or state.out_folder
        banner = cfg.get("bannerPath", "").strip()

        if not raw_src:
            state.log("[Ошибка] Вставь ссылку на видео или выбери файл.")
            return
        if not bg_dir or not os.path.isdir(bg_dir):
            state.log("[Ошибка] Выбери папку с нижними фоновыми видео.")
            return

        bgs = (
            glob.glob(os.path.join(bg_dir, "*.mp4"))
            + glob.glob(os.path.join(bg_dir, "*.mov"))
            + glob.glob(os.path.join(bg_dir, "*.mkv"))
        )
        if not bgs:
            state.log("[Ошибка] В выбранной папке фонов нет видеофайлов (.mp4/.mov/.mkv).")
            return

        ff, fp = get_ffmpeg_paths()
        if not ff or not fp:
            state.log("[Ошибка] Не найден ffmpeg.exe или ffprobe.exe.")
            return

        media_ref = resolve_video_source(state, raw_src)
        if not media_ref:
            state.log("[Ошибка] Не удалось подготовить источник видео.")
            return

        top_path = os.path.join(state.temp_dir, "preview_top.jpg")
        if capture_frame_jpg(media_ref, top_path, ff, w=480, h=480, seek=6.0):
            state.top_img_ver = str(time.time())

        clip_len = max(5, int(cfg.get("clipLen", 30)))
        clip_count = max(1, int(cfg.get("clipCount", 5)))
        mode = cfg.get("momentMode", "loud")
        sens = float(cfg.get("sensitivity", 1.0))
        offset = float(cfg.get("offsetSec", 0.0))

        state.pct = 20
        state.stage = "Поиск моментов..."
        state.log("Анализирую таймкоды...")

        if mode == "manual" and cfg.get("customTimes"):
            parts = [p.strip() for p in cfg.get("customTimes").split(",")]
            moments = []
            for p in parts:
                try:
                    moments.append(max(0.0, float(p)))
                except ValueError:
                    pass
            if not moments:
                moments = [0.0]
        elif mode == "even":
            moments = find_moments_even(media_ref, fp, clip_len=clip_len, top_n=clip_count, offset_sec=offset)
        else:
            moments = find_moments_energy(media_ref, ff, fp, clip_len=clip_len, top_n=clip_count, sensitivity=sens, offset_sec=offset)

        state.log(f"Таймкоды старта (сек): {moments}")
        os.makedirs(out_dir, exist_ok=True)

        res_str = cfg.get("resPreset", "1080x1920")
        try:
            out_w, out_h = [int(x) for x in res_str.split("x")]
        except Exception:
            out_w, out_h = 1080, 1920

        fps = max(15, min(60, int(cfg.get("fpsVal", 30))))
        crf = max(15, min(32, int(cfg.get("crfVal", 20))))
        preset = cfg.get("x264Preset", "veryfast")
        abit = cfg.get("audioBitrate", "192k")
        prefix = cfg.get("filePrefix", "ae_short")

        share = max(0.25, min(0.75, float(cfg.get("bgShare", 0.5))))
        bot_h = int(out_h * share)
        bot_h -= bot_h % 2
        top_h = out_h - bot_h

        total = len(moments)
        for idx, start_sec in enumerate(moments, 1):
            bg = random.choice(bgs)
            bg_dur = get_duration(bg, fp)
            bg_start = random.uniform(0, max(0.0, bg_dur - clip_len - 1)) if bg_dur > clip_len + 1 else 0.0

            bot_path = os.path.join(state.temp_dir, "preview_bot.jpg")
            if capture_frame_jpg(bg, bot_path, ff, w=480, h=480, seek=bg_start + 1.0):
                state.bot_img_ver = str(time.time())

            out_file = os.path.join(out_dir, f"{prefix}_{idx:02d}.mp4")
            state.stage = f"Рендер ролика {idx}/{total}..."
            state.log(f"[{idx}/{total}] Собираю {os.path.basename(out_file)} ({out_w}x{out_h}, {fps}fps)...")

            bot_vf = f"scale={out_w}:{bot_h}:force_original_aspect_ratio=increase,crop={out_w}:{bot_h},fps={fps}"
            if cfg.get("mirrorBg"):
                bot_vf += ",hflip"

            fc = (
                f"[0:v]scale={out_w}:{top_h}:force_original_aspect_ratio=increase,crop={out_w}:{top_h},fps={fps}[top];"
                f"[1:v]{bot_vf}[bot];"
                f"[top][bot]vstack=inputs=2[base]"
            )

            cmd = [
                ff, "-y",
                "-ss", str(start_sec), "-t", str(clip_len), "-i", media_ref,
                "-stream_loop", "-1", "-ss", str(bg_start), "-t", str(clip_len), "-i", bg
            ]

            if banner and os.path.exists(banner):
                bw = int(out_w * max(0.2, min(1.0, int(cfg.get("bannerScale", 65)) / 100.0)))
                alpha = max(0.1, min(1.0, float(cfg.get("bannerAlpha", 1.0))))
                bpos = cfg.get("bannerPos", "center")
                if bpos == "top":
                    y_expr = "110"
                elif bpos == "bottom":
                    y_expr = "H-h-170"
                else:
                    y_expr = f"{top_h}-h/2"
                cmd.extend(["-i", banner])
                fc += (
                    f";[2:v]scale={bw}:-1,format=rgba,colorchannelmixer=aa={alpha:.2f}[bnr];"
                    f"[base][bnr]overlay=(W-w)/2:{y_expr}[outv]"
                )
                vmap = "[outv]"
            else:
                vmap = "[base]"

            cmd.extend([
                "-filter_complex", fc,
                "-map", vmap,
                "-map", "0:a?",
                "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                "-c:a", "aac", "-b:a", abit,
                "-shortest",
                out_file
            ])

            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0 or not os.path.exists(out_file) or os.path.getsize(out_file) < 1024:
                err_lines = (proc.stderr or "").strip().splitlines()
                err_msg = err_lines[-1] if err_lines else "Неизвестная ошибка FFmpeg"
                state.log(f"[Ошибка клипа {idx}] {err_msg}")
            else:
                state.log(f"[OK] Готово: {os.path.basename(out_file)}")

            state.pct = 20 + int((idx / total) * 80)

        state.pct = 100
        state.stage = "Сборка завершена"
        state.status = "Готово"
        state.log(f"Все готовые ролики в папке: {out_dir}")

        if cfg.get("openOut") and os.path.isdir(out_dir):
            try:
                os.startfile(out_dir)
            except Exception:
                pass
    except Exception as e:
        state.status = "Ошибка"
        state.log(f"[Критическая ошибка] {e}")
    finally:
        state.running = False


def make_handler(state: StudioState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, obj, code=200):
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_file(self, path, mime):
            if not os.path.exists(path):
                self.send_response(404)
                self.end_headers()
                return
            with open(path, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == "/api/state":
                self._send_json(state.to_dict())
                return
            if parsed.path == "/preview_top.jpg":
                self._send_file(os.path.join(state.temp_dir, "preview_top.jpg"), "image/jpeg")
                return
            if parsed.path == "/preview_bot.jpg":
                self._send_file(os.path.join(state.temp_dir, "preview_bot.jpg"), "image/jpeg")
                return
            if parsed.path == "/api/pick":
                qs = parse_qs(parsed.query)
                kind = qs.get("kind", ["video"])[0]
                chosen = ""
                if kind == "video":
                    chosen = filedialog.askopenfilename(
                        parent=state.tk_root,
                        filetypes=[("Video", "*.mp4 *.mov *.mkv *.avi *.webm")]
                    ) or ""
                elif kind == "banner":
                    chosen = filedialog.askopenfilename(
                        parent=state.tk_root,
                        filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")]
                    ) or ""
                elif kind in ("bg", "out"):
                    chosen = filedialog.askdirectory(parent=state.tk_root) or ""
                self._send_json({"path": chosen})
                return

            html = HTML_AE_STUDIO.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)

        def do_POST(self):
            parsed = urlparse(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            data = json.loads(raw or "{}")

            if parsed.path == "/api/preview":
                threading.Thread(
                    target=update_previews_worker,
                    args=(state, data.get("videoSrc", ""), data.get("bgFolder", "")),
                    daemon=True
                ).start()
                self._send_json({"ok": True})
                return

            if parsed.path == "/api/start":
                threading.Thread(target=run_render_worker, args=(state, data), daemon=True).start()
                self._send_json({"ok": True})
                return

            self._send_json({"ok": False}, code=404)

    return Handler


def main():
    tk_root = tk.Tk()
    tk_root.withdraw()
    temp_dir = tempfile.mkdtemp(prefix="ae_cut_studio_")
    state = StudioState(tk_root, temp_dir)

    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}"
    profile_dir = os.path.join(os.path.expanduser("~"), "AppData", "Local", "AECutStudio", "profile")

    threading.Thread(target=server.serve_forever, daemon=True).start()
    open_app_window(url, profile_dir)
    state.log("AE Motion Cut Studio запущена.")

    ctrl = tk.Toplevel(tk_root)
    ctrl.title("AE CUT // Процесс")
    ctrl.geometry("350x135")
    ctrl.configure(bg="#10131c")
    tk.Label(ctrl, text="AE CUT STUDIO активна", bg="#10131c", fg="#eef2ff", font=("Segoe UI", 11, "bold")).pack(pady=(14, 4))
    tk.Label(ctrl, text="Закрой это окно, чтобы завершить работу.", bg="#10131c", fg="#8b95b0", font=("Segoe UI", 9)).pack()
    tk.Button(
        ctrl, text="Открыть окно снова", bg="#4f7cff", fg="#ffffff",
        relief="flat", padx=14, pady=6, cursor="hand2", command=lambda: open_app_window(url, profile_dir)
    ).pack(pady=10)
    ctrl.protocol("WM_DELETE_WINDOW", lambda: (server.shutdown(), tk_root.destroy()))
    tk_root.mainloop()


if __name__ == "__main__":
    main()
