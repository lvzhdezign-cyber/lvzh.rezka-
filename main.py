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

NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def run_hidden(cmd, timeout=None, text=False):
    return subprocess.run(
        cmd,
        capture_output=True,
        text=text,
        timeout=timeout,
        creationflags=NO_WINDOW,
    )


def popen_hidden(cmd):
    return subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=NO_WINDOW,
    )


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


def get_ytdlp_cmd():
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    candidates = [
        os.path.join(base_dir, "yt-dlp.exe"),
        os.path.join(base_dir, "_internal", "yt-dlp.exe"),
        shutil.which("yt-dlp"),
    ]
    found = next((p for p in candidates if p and os.path.exists(p)), None)
    if found:
        return [found]
    return [sys.executable, "-m", "yt_dlp"]


def get_duration(video_path, ffprobe_bin):
    if not video_path or not ffprobe_bin:
        return 0.0
    cmd = [
        ffprobe_bin, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path,
    ]
    res = run_hidden(cmd, timeout=25, text=True)
    try:
        return max(0.0, float((res.stdout or "").strip()))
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
        "-f", "s16le", "-",
    ]
    proc = run_hidden(cmd, timeout=90, text=False)
    audio = np.frombuffer(proc.stdout or b"", dtype=np.int16).astype(np.float32)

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
            "--window-size=1380,880",
            "--disable-features=TranslateUI",
        ]
        popen_hidden(cmd)
        return True
    import webbrowser
    webbrowser.open(url)
    return False


def escape_drawtext(txt: str) -> str:
    return (
        txt.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


def find_font_file(font_name: str):
    win_fonts = r"C:\Windows\Fonts"
    mapping = {
        "Impact": ["impact.ttf"],
        "Arial Black": ["ariblk.ttf"],
        "Arial": ["arial.ttf", "arialbd.ttf"],
        "Segoe UI": ["segoeui.ttf", "segoeuib.ttf"],
        "Verdana": ["verdana.ttf", "verdanab.ttf"],
        "Tahoma": ["tahoma.ttf", "tahomabd.ttf"],
        "Trebuchet MS": ["trebuc.ttf", "trebucbd.ttf"],
        "Georgia": ["georgia.ttf", "georgiab.ttf"],
        "Times New Roman": ["times.ttf", "timesbd.ttf"],
        "Comic Sans MS": ["comic.ttf", "comicbd.ttf"],
        "Consolas": ["consola.ttf", "consolab.ttf"],
        "Courier New": ["cour.ttf", "courbd.ttf"],
        "Lucida Console": ["lucon.ttf"],
        "Montserrat": ["Montserrat-Bold.ttf", "Montserrat-Regular.ttf", "arialbd.ttf"],
        "Bebas Neue": ["BebasNeue-Regular.ttf", "impact.ttf"],
        "Oswald": ["Oswald-Bold.ttf", "impact.ttf"],
        "Roboto": ["Roboto-Bold.ttf", "Roboto-Regular.ttf", "arial.ttf"],
        "Inter": ["Inter-Bold.ttf", "Inter-Regular.ttf", "segoeui.ttf"],
    }
    if os.path.isdir(win_fonts):
        for cand in mapping.get(font_name, []):
            p = os.path.join(win_fonts, cand)
            if os.path.exists(p):
                return p.replace("\\", "/").replace(":", "\\:")
        default_p = os.path.join(win_fonts, "arial.ttf")
        if os.path.exists(default_p):
            return default_p.replace("\\", "/").replace(":", "\\:")
    return None


def generate_balls_bg_video(ff_bin, out_mp4, w, h, fps, duration, preset_key):
    """Генерирует плавный анимированный фон с шарами через FFmpeg."""
    palettes = {
        "balls_neon": ("#070913", "0x7c5cff", "0x22d3ee", "0xf43f5e"),
        "balls_gold": ("#0b0906", "0xf59e0b", "0xfbbf24", "0xf97316"),
        "balls_emerald": ("#050c0a", "0x10b981", "0x34d399", "0x06b6d4"),
        "balls_violet": ("#090612", "0xa855f7", "0xec4899", "0x6366f1"),
        "balls_ice": ("#050b12", "0x38bdf8", "0x818cf8", "0x2dd4bf"),
        "balls_lava": ("#100607", "0xef4444", "0xf97316", "0xeab308"),
    }
    bg_hex, c1, c2, c3 = palettes.get(preset_key, palettes["balls_neon"])
    # Рисуем движущиеся шары через geq / overlay с плавным дрейфом
    filter_expr = (
        f"color=c={bg_hex}:s={w}x{h}:r={fps}:d={duration},"
        f"geq="
        f"r='clip(r(X,Y) + 95*exp(-((X-({w}*0.5+{w}*0.28*sin(T*1.3)))^2 + (Y-({h}*0.5+{h}*0.22*cos(T*1.1)))^2)/({w}*180)) + 75*exp(-((X-({w}*0.3+{w}*0.25*cos(T*1.5)))^2 + (Y-({h}*0.4+{h}*0.26*sin(T*1.2)))^2)/({w}*140)), 0, 255)':"
        f"g='clip(g(X,Y) + 70*exp(-((X-({w}*0.65+{w}*0.22*cos(T*1.4)))^2 + (Y-({h}*0.55+{h}*0.24*sin(T*1.6)))^2)/({w}*160)) + 55*exp(-((X-({w}*0.5+{w}*0.28*sin(T*1.3)))^2 + (Y-({h}*0.5+{h}*0.22*cos(T*1.1)))^2)/({w}*180)), 0, 255)':"
        f"b='clip(b(X,Y) + 110*exp(-((X-({w}*0.5+{w}*0.28*sin(T*1.3)))^2 + (Y-({h}*0.5+{h}*0.22*cos(T*1.1)))^2)/({w}*190)) + 90*exp(-((X-({w}*0.35+{w}*0.24*sin(T*1.7)))^2 + (Y-({h}*0.65+{h}*0.20*cos(T*1.4)))^2)/({w}*150)), 0, 255)',"
        f"gblur=sigma=18"
    )
    cmd = [
        ff_bin, "-y",
        "-f", "lavfi",
        "-i", filter_expr,
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
        "-pix_fmt", "yuv420p",
        out_mp4,
    ]
    res = run_hidden(cmd, timeout=120, text=True)
    return os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 1024


HTML_AE_BALLS_STUDIO = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>AE CUT // Balls BG & Typography Studio</title>
<style>
  :root {
    --bg: #07090e;
    --panel: #10141f;
    --panel-2: #171d2c;
    --line: rgba(255,255,255,0.08);
    --line-hi: rgba(114, 137, 255, 0.42);
    --text: #f1f5ff;
    --muted: #8e98b3;
    --ae-blue: #4f7cff;
    --ae-violet: #9b6bff;
    --ae-cyan: #22d3ee;
    --ae-pink: #ec4899;
    --ae-green: #22c55e;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: 'Segoe UI', Inter, Arial, sans-serif;
    min-height: 100vh; overflow-x: hidden; position: relative;
  }

  /* Живые блики AE */
  .flare-1 {
    position: fixed; top: -180px; left: -140px; width: 560px; height: 560px;
    background: radial-gradient(circle, rgba(79,124,255,0.26), transparent 70%);
    filter: blur(28px); pointer-events: none; z-index: 0;
    animation: driftA 10s ease-in-out infinite alternate;
  }
  .flare-2 {
    position: fixed; top: 18%; right: -160px; width: 520px; height: 520px;
    background: radial-gradient(circle, rgba(155,107,255,0.22), transparent 70%);
    filter: blur(30px); pointer-events: none; z-index: 0;
    animation: driftB 12s ease-in-out infinite alternate;
  }
  .flare-3 {
    position: fixed; bottom: -200px; left: 28%; width: 620px; height: 420px;
    background: radial-gradient(circle, rgba(34,211,238,0.15), transparent 72%);
    filter: blur(34px); pointer-events: none; z-index: 0;
  }
  @keyframes driftA { 0% { transform: translate(0,0) scale(1); } 100% { transform: translate(45px,30px) scale(1.08); } }
  @keyframes driftB { 0% { transform: translate(0,0) scale(1); } 100% { transform: translate(-35px,-30px) scale(1.07); } }

  .wrap { position: relative; z-index: 1; max-width: 1400px; margin: 0 auto; padding: 14px 20px 84px; }

  .topbar {
    display: flex; align-items: center; justify-content: space-between;
    background: rgba(16, 20, 31, 0.88); backdrop-filter: blur(16px);
    border: 1px solid var(--line); border-radius: 14px; padding: 10px 16px; margin-bottom: 14px;
  }
  .brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 16px; }
  .badge {
    background: linear-gradient(135deg, var(--ae-blue), var(--ae-violet));
    color: #fff; font-weight: 900; font-size: 12px; padding: 5px 9px; border-radius: 8px;
    box-shadow: 0 0 18px rgba(79,124,255,0.45);
  }
  .tabs { display: flex; gap: 6px; }
  .tab-btn {
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 6px 13px; border-radius: 9px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .tab-btn.active { color: #fff; background: rgba(79,124,255,0.2); border-color: rgba(79,124,255,0.45); }
  .chip-status {
    font-size: 12px; font-weight: 700; padding: 6px 12px; border-radius: 999px;
    background: rgba(255,255,255,0.05); border: 1px solid var(--line); color: var(--ae-cyan);
  }

  .grid { display: grid; grid-template-columns: 1.38fr 1fr; gap: 14px; }
  @media (max-width: 1040px) { .grid { grid-template-columns: 1fr; } }

  .panel {
    background: linear-gradient(180deg, rgba(22, 27, 42, 0.84), rgba(13, 16, 25, 0.94));
    backdrop-filter: blur(14px); border: 1px solid var(--line); border-radius: 16px;
    padding: 14px 16px; margin-bottom: 12px; box-shadow: 0 12px 32px rgba(0,0,0,0.45);
  }
  .panel:hover { border-color: var(--line-hi); }
  .panel-head {
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 10px; padding-bottom: 8px; border-bottom: 1px solid var(--line);
  }
  .panel-title { font-size: 13px; font-weight: 700; }
  .panel-sub { font-size: 11px; color: var(--muted); }

  .view { display: none; animation: pop 0.2s ease; }
  .view.active { display: block; }
  @keyframes pop { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

  .row-in { display: flex; gap: 8px; margin-bottom: 8px; }
  input[type="text"], input[type="number"], input[type="color"], select {
    width: 100%; background: #090c14; border: 1px solid var(--line);
    color: var(--text); border-radius: 10px; padding: 8px 10px; font-size: 12.5px; outline: none;
  }
  input[type="color"] { height: 35px; padding: 2px 4px; cursor: pointer; }
  input:focus, select:focus { border-color: var(--ae-blue); }

  .btn {
    background: var(--panel-2); border: 1px solid var(--line); color: var(--text);
    padding: 8px 12px; border-radius: 10px; font-size: 12px; font-weight: 600; cursor: pointer; white-space: nowrap;
  }
  .btn:hover { background: #21283d; }
  .btn-hi { background: linear-gradient(135deg, var(--ae-blue), var(--ae-violet)); border: none; color: #fff; font-weight: 700; }
  .btn-go {
    width: 100%; padding: 12px 16px; border: none; border-radius: 12px;
    background: linear-gradient(135deg, var(--ae-blue), var(--ae-violet) 55%, var(--ae-cyan));
    color: #fff; font-size: 14px; font-weight: 800; letter-spacing: 0.4px;
    cursor: pointer; box-shadow: 0 8px 26px rgba(79,124,255,0.45);
  }

  .g2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-bottom: 8px; }
  .g3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 8px; }
  .g4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 8px; }
  label.lbl { display: block; font-size: 11px; color: var(--muted); margin-bottom: 4px; font-weight: 600; }

  .chk {
    display: flex; align-items: center; gap: 6px; font-size: 12px;
    padding: 6px 8px; background: rgba(255,255,255,0.025); border: 1px solid var(--line); border-radius: 9px; cursor: pointer;
  }
  .chk input { width: auto; margin: 0; }

  /* Сетка фонов с шарами — клик выбирает и запускает живое видео */
  .balls-grid {
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 10px;
  }
  .ball-card {
    height: 78px; border-radius: 12px; border: 1px solid var(--line);
    position: relative; overflow: hidden; cursor: pointer;
    display: flex; align-items: flex-end; padding: 8px 10px;
    transition: transform 0.16s, border-color 0.2s, box-shadow 0.2s;
    background: #090d18;
  }
  .ball-card:hover { transform: translateY(-2px); border-color: rgba(255,255,255,0.28); }
  .ball-card.active {
    border-color: var(--ae-cyan);
    box-shadow: 0 0 22px rgba(34,211,238,0.28);
  }
  .ball-card canvas { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
  .ball-card span {
    position: relative; z-index: 2; font-size: 11.5px; font-weight: 800;
    text-shadow: 0 2px 10px rgba(0,0,0,0.9);
  }

  /* Композиция 9:16 с живым canvas фоном шаров и текстом */
  .stage {
    width: 236px; height: 420px; margin: 0 auto 10px; border-radius: 18px;
    border: 1.5px solid rgba(114,137,255,0.48); overflow: hidden;
    position: relative; background: #05070c;
    box-shadow: 0 18px 42px rgba(0,0,0,0.68), 0 0 30px rgba(79,124,255,0.18);
  }
  .st-top {
    width: 100%; height: 50%; position: relative; overflow: hidden;
    background: linear-gradient(180deg, #172036, #0d121e);
    display: flex; align-items: center; justify-content: center;
  }
  .st-top img { width: 100%; height: 100%; object-fit: cover; display: none; }
  .st-top-ph { text-align: center; font-size: 11px; font-weight: 700; color: #cbd5e1; padding: 8px; }

  .st-bot {
    width: 100%; flex: 1; position: relative; overflow: hidden;
    background: #070912;
  }
  .st-bot canvas { width: 100%; height: 100%; display: block; }
  .st-bot img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: none; }

  .st-text-top {
    position: absolute; top: 10px; left: 50%; transform: translateX(-50%);
    z-index: 5; padding: 4px 10px; border-radius: 8px; max-width: 94%;
    text-align: center; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .st-banner {
    position: absolute; left: 50%; transform: translateX(-50%); z-index: 5;
    background: linear-gradient(90deg, var(--ae-blue), var(--ae-violet));
    color: #fff; font-weight: 800; font-size: 10px; padding: 4px 12px; border-radius: 999px;
  }
  .st-text-bot {
    position: absolute; bottom: 10px; left: 50%; transform: translateX(-50%);
    z-index: 5; padding: 4px 10px; border-radius: 8px; max-width: 94%;
    text-align: center; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }

  .prog-box { background: #090c14; border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; }
  .bar-bg { height: 7px; border-radius: 999px; background: rgba(255,255,255,0.08); overflow: hidden; margin-top: 6px; }
  .bar-fill { height: 100%; width: 0%; background: linear-gradient(90deg, var(--ae-blue), var(--ae-cyan)); transition: width 0.25s; }

  .log {
    background: #070910; border: 1px solid var(--line); border-radius: 10px;
    padding: 8px 10px; height: 145px; overflow-y: auto;
    font-family: Consolas, monospace; font-size: 11px; color: #cbd5e1;
  }

  .dock {
    position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%);
    background: rgba(13, 16, 25, 0.92); backdrop-filter: blur(18px);
    border: 1px solid rgba(255,255,255,0.12); border-radius: 16px;
    padding: 5px 8px; display: flex; gap: 4px; z-index: 30;
  }
  .dock-btn {
    background: transparent; border: none; color: var(--muted);
    padding: 7px 14px; border-radius: 11px; font-size: 12px; font-weight: 700; cursor: pointer;
  }
  .dock-btn.active { background: rgba(79,124,255,0.22); color: #fff; }
</style>
</head>
<body>
  <div class="flare-1"></div>
  <div class="flare-2"></div>
  <div class="flare-3"></div>

  <div class="wrap">
    <div class="topbar">
      <div class="brand">
        <span class="badge">AE</span>
        <span>MOTION CUT STUDIO <span style="color:var(--muted);font-weight:500;font-size:12px;">// Шары, текст и 9:16</span></span>
      </div>
      <div class="tabs">
        <button class="tab-btn active" data-v="v_main" onclick="openView('v_main')">Фоны и нарезка</button>
        <button class="tab-btn" data-v="v_text" onclick="openView('v_text')">Текст и шрифты</button>
        <button class="tab-btn" data-v="v_out" onclick="openView('v_out')">Качество и рендер</button>
      </div>
      <div class="chip-status" id="statusChip">Готово</div>
    </div>

    <div class="grid">
      <div>
        <!-- ВКЛАДКА 1: ФОНЫ С ШАРАМИ И НАРЕЗКА -->
        <div class="view active" id="v_main">
          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Источник видео и папки</span>
              <span class="panel-sub">Ссылка или локальный файл</span>
            </div>
            <div class="row-in">
              <input type="text" id="videoSrc" placeholder="Вставь ссылку (YouTube / Shorts / видео) или путь к файлу...">
              <button class="btn btn-hi" onclick="fetchFrame()">Кадр</button>
              <button class="btn" onclick="pickPath('video')">Файл</button>
            </div>
            <div class="row-in">
              <input type="text" id="bgFolder" placeholder="Своя папка с фоновыми .mp4 (или оставь пустой — будут шары)">
              <button class="btn" onclick="pickPath('bg')">Папка фонов</button>
            </div>
            <div class="row-in">
              <input type="text" id="bannerPath" placeholder="Баннер (.png / .jpg / .webp) — опционально">
              <button class="btn" onclick="pickPath('banner')">Баннер</button>
            </div>
            <div class="row-in">
              <input type="text" id="outFolder" placeholder="Куда сохранять готовые ролики...">
              <button class="btn" onclick="pickPath('out')">Куда</button>
            </div>
          </div>

          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Нижние фоны с шарами (нажми на фон — запустится видео)</span>
              <span class="panel-sub" id="activeBallLabel">Активен: Неоновые шары</span>
            </div>

            <div class="balls-grid" id="ballsGrid">
              <div class="ball-card active" data-key="balls_neon" data-title="Неоновые шары" onclick="chooseBall(this)">
                <canvas></canvas><span>Неоновые шары</span>
              </div>
              <div class="ball-card" data-key="balls_gold" data-title="Золотые шары" onclick="chooseBall(this)">
                <canvas></canvas><span>Золотые шары</span>
              </div>
              <div class="ball-card" data-key="balls_emerald" data-title="Изумрудные шары" onclick="chooseBall(this)">
                <canvas></canvas><span>Изумрудные шары</span>
              </div>
              <div class="ball-card" data-key="balls_violet" data-title="Фиолетовые шары" onclick="chooseBall(this)">
                <canvas></canvas><span>Фиолетовые шары</span>
              </div>
              <div class="ball-card" data-key="balls_ice" data-title="Ледяные шары" onclick="chooseBall(this)">
                <canvas></canvas><span>Ледяные шары</span>
              </div>
              <div class="ball-card" data-key="balls_lava" data-title="Огненные шары" onclick="chooseBall(this)">
                <canvas></canvas><span>Огненные шары</span>
              </div>
            </div>

            <div class="g4">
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
                <select id="bgShare" onchange="syncPreview()">
                  <option value="0.5" selected>50% (половина)</option>
                  <option value="0.6">60% низ</option>
                  <option value="0.7">70% низ</option>
                  <option value="0.35">35% низ</option>
                </select>
              </div>
              <div>
                <label class="lbl">Поиск моментов</label>
                <select id="momentMode">
                  <option value="loud" selected>По громкости</option>
                  <option value="even">Равномерно</option>
                </select>
              </div>
            </div>

            <div class="g3">
              <label class="chk"><input type="checkbox" id="muteBg" checked> Заглушить звук фона</label>
              <label class="chk"><input type="checkbox" id="mirrorBg"> Отзеркалить фон</label>
              <label class="chk"><input type="checkbox" id="openOut" checked> Открыть папку после</label>
            </div>
          </div>
        </div>

        <!-- ВКЛАДКА 2: ТЕКСТ И ШРИФТЫ -->
        <div class="view" id="v_text">
          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Текстовые слои и выбор шрифта</span>
              <span class="panel-sub">Отображаются в превью и вшиваются в видео</span>
            </div>

            <div class="g2">
              <div>
                <label class="lbl">Верхний текст / хук</label>
                <input type="text" id="topText" value="ЖЕСТКИЙ МОМЕНТ ИЗ ЭФИРА" oninput="syncPreview()">
              </div>
              <div>
                <label class="lbl">Нижний текст / подпись</label>
                <input type="text" id="botText" value="ПОДПИШИСЬ • НОВЫЕ НАРЕЗКИ" oninput="syncPreview()">
              </div>
            </div>

            <div class="g4">
              <div>
                <label class="lbl">Шрифт</label>
                <select id="fontFamily" onchange="syncPreview()">
                  <option value="Impact" selected>Impact (жирный)</option>
                  <option value="Arial Black">Arial Black</option>
                  <option value="Montserrat">Montserrat</option>
                  <option value="Bebas Neue">Bebas Neue</option>
                  <option value="Oswald">Oswald</option>
                  <option value="Roboto">Roboto</option>
                  <option value="Inter">Inter</option>
                  <option value="Segoe UI">Segoe UI</option>
                  <option value="Verdana">Verdana</option>
                  <option value="Trebuchet MS">Trebuchet MS</option>
                  <option value="Georgia">Georgia</option>
                  <option value="Times New Roman">Times New Roman</option>
                  <option value="Comic Sans MS">Comic Sans MS</option>
                  <option value="Consolas">Consolas</option>
                  <option value="Courier New">Courier New</option>
                  <option value="Lucida Console">Lucida Console</option>
                </select>
              </div>
              <div>
                <label class="lbl">Размер текста (px)</label>
                <input type="number" id="fontSize" value="44" min="20" max="96" onchange="syncPreview()">
              </div>
              <div>
                <label class="lbl">Цвет текста</label>
                <input type="color" id="fontColor" value="#ffffff" onchange="syncPreview()">
              </div>
              <div>
                <label class="lbl">Цвет плашки</label>
                <input type="color" id="boxColor" value="#090c14" onchange="syncPreview()">
              </div>
            </div>

            <div class="g3">
              <label class="chk"><input type="checkbox" id="showTopText" checked onchange="syncPreview()"> Вшить верхний текст</label>
              <label class="chk"><input type="checkbox" id="showBotText" checked onchange="syncPreview()"> Вшить нижний текст</label>
              <label class="chk"><input type="checkbox" id="showTextBox" checked onchange="syncPreview()"> Подложка под текст</label>
            </div>

            <div class="g3">
              <div>
                <label class="lbl">Позиция баннера</label>
                <select id="bannerPos" onchange="syncPreview()">
                  <option value="center" selected>На стыке</option>
                  <option value="top">Сверху</option>
                  <option value="bottom">Снизу</option>
                </select>
              </div>
              <div>
                <label class="lbl">Ширина баннера (%)</label>
                <input type="number" id="bannerScale" value="65" min="20" max="100" onchange="syncPreview()">
              </div>
              <div>
                <label class="lbl">Прозрачность баннера</label>
                <input type="number" id="bannerAlpha" value="1.0" min="0.1" max="1.0" step="0.1">
              </div>
            </div>
          </div>
        </div>

        <!-- ВКЛАДКА 3: КАЧЕСТВО И РЕНДЕР -->
        <div class="view" id="v_out">
          <div class="panel">
            <div class="panel-head">
              <span class="panel-title">Параметры экспорта и качества</span>
              <span class="panel-sub">H.264 / MP4</span>
            </div>
            <div class="g3">
              <div>
                <label class="lbl">Разрешение</label>
                <select id="resPreset">
                  <option value="1080x1920" selected>1080×1920 Full HD</option>
                  <option value="720x1280">720×1280 HD</option>
                  <option value="540x960">540×960 Быстро</option>
                </select>
              </div>
              <div>
                <label class="lbl">FPS</label>
                <select id="fpsVal">
                  <option value="30" selected>30 FPS</option>
                  <option value="60">60 FPS</option>
                  <option value="24">24 FPS</option>
                </select>
              </div>
              <div>
                <label class="lbl">Качество CRF (15–30)</label>
                <input type="number" id="crfVal" value="20" min="15" max="30">
              </div>
            </div>
            <div class="g3">
              <div>
                <label class="lbl">Пресет скорости</label>
                <select id="x264Preset">
                  <option value="veryfast" selected>veryfast</option>
                  <option value="ultrafast">ultrafast</option>
                  <option value="fast">fast</option>
                  <option value="medium">medium</option>
                </select>
              </div>
              <div>
                <label class="lbl">Аудиобитрейт</label>
                <select id="audioBitrate">
                  <option value="192k" selected>192 kbps</option>
                  <option value="128k">128 kbps</option>
                  <option value="256k">256 kbps</option>
                </select>
              </div>
              <div>
                <label class="lbl">Префикс файлов</label>
                <input type="text" id="filePrefix" value="ae_clip">
              </div>
            </div>
          </div>
        </div>

        <button class="btn-go" id="goBtn" onclick="startRender()">▶ НАРЕЗАТЬ РОЛИКИ 9:16</button>
      </div>

      <!-- ПРАВАЯ КОЛОНКА: ПРЕВЬЮ С ШАРАМИ + ТЕКСТ + ЛОГ -->
      <div>
        <div class="panel">
          <div class="panel-head">
            <span class="panel-title">Живое превью 9:16</span>
            <span class="panel-sub" id="prevBadge">Фон: Неоновые шары • ▶ Играет</span>
          </div>

          <div class="stage">
            <div class="st-top" id="stTop">
              <img id="topImg" src="" alt="">
              <div class="st-top-ph" id="topPh">ВЕРХ: ВИДЕО<br>Ссылка или файл</div>
            </div>

            <div class="st-bot" id="stBot">
              <canvas id="mainBallsCanvas" width="236" height="210"></canvas>
              <img id="botImg" src="" alt="">
            </div>

            <div class="st-text-top" id="prevTopText">ЖЕСТКИЙ МОМЕНТ ИЗ ЭФИРА</div>
            <div class="st-banner" id="prevBanner">БАННЕР</div>
            <div class="st-text-bot" id="prevBotText">ПОДПИШИСЬ • НОВЫЕ НАРЕЗКИ</div>
          </div>

          <div class="prog-box">
            <div style="display:flex;justify-content:space-between;font-size:12px;">
              <span id="stageTxt" style="font-weight:700;">Ожидание запуска</span>
              <span id="pctTxt" style="color:var(--ae-cyan);font-weight:800;">0%</span>
            </div>
            <div class="bar-bg"><div class="bar-fill" id="barFill"></div></div>
          </div>
        </div>

        <div class="panel">
          <div class="panel-head">
            <span class="panel-title">Консоль</span>
            <button class="btn" style="padding:4px 8px;font-size:11px;" onclick="document.getElementById('logBox').innerHTML=''">Очистить</button>
          </div>
          <div class="log" id="logBox"></div>
        </div>
      </div>
    </div>
  </div>

  <div class="dock">
    <button class="dock-btn active" onclick="openView('v_main', this)">Фоны и нарезка</button>
    <button class="dock-btn" onclick="openView('v_text', this)">Текст и шрифты</button>
    <button class="dock-btn" onclick="openView('v_out', this)">Качество и рендер</button>
  </div>

<script>
  const BALL_THEMES = {
    balls_neon:    { bg: "#070914", colors: ["#7c5cff", "#22d3ee", "#ec4899", "#3b82f6"] },
    balls_gold:    { bg: "#0c0905", colors: ["#f59e0b", "#fbbf24", "#fb923c", "#fde047"] },
    balls_emerald: { bg: "#050d0a", colors: ["#10b981", "#34d399", "#22d3ee", "#059669"] },
    balls_violet:  { bg: "#0b0714", colors: ["#a855f7", "#ec4899", "#818cf8", "#c084fc"] },
    balls_ice:     { bg: "#060c14", colors: ["#38bdf8", "#818cf8", "#2dd4bf", "#bae6fd"] },
    balls_lava:    { bg: "#120607", colors: ["#ef4444", "#f97316", "#eab308", "#fb7185"] },
  };

  let activeBallKey = "balls_neon";
  let activeBallTitle = "Неоновые шары";
  let ballPlaying = true;
  let tPhase = 0;

  const orbs = Array.from({ length: 9 }, (_, i) => ({
    xFrac: 0.15 + ((i * 19) % 70) / 100,
    yFrac: 0.2 + ((i * 29) % 65) / 100,
    r: 14 + (i % 4) * 7,
    vx: (i % 2 === 0 ? 1 : -1) * (0.004 + (i % 3) * 0.0015),
    vy: (i % 3 === 0 ? -1 : 1) * (0.003 + (i % 4) * 0.0012),
    cIdx: i % 4
  }));

  function drawBallsScene(ctx, w, h, themeKey, phase, isMain) {
    const th = BALL_THEMES[themeKey] || BALL_THEMES.balls_neon;
    ctx.fillStyle = th.bg;
    ctx.fillRect(0, 0, w, h);

    for (const o of orbs) {
      const cx = (o.xFrac + Math.sin(phase * 1.4 + o.r) * 0.14) * w;
      const cy = (o.yFrac + Math.cos(phase * 1.2 + o.r * 0.7) * 0.16) * h;
      const rad = Math.max(8, o.r * (isMain ? 1.15 : 0.65));
      const col = th.colors[o.cIdx % th.colors.length];

      const grad = ctx.createRadialGradient(cx - rad * 0.25, cy - rad * 0.25, rad * 0.1, cx, cy, rad);
      grad.addColorStop(0, "#ffffff");
      grad.addColorStop(0.28, col);
      grad.addColorStop(1, "rgba(0,0,0,0)");

      ctx.globalAlpha = isMain ? 0.85 : 0.75;
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, rad * 1.35, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1.0;
  }

  function animLoop() {
    if (ballPlaying) {
      tPhase += 0.035;
    }
    const mainC = document.getElementById("mainBallsCanvas");
    if (mainC) {
      drawBallsScene(mainC.getContext("2d"), mainC.width, mainC.height, activeBallKey, tPhase, true);
    }
    document.querySelectorAll(".ball-card").forEach(card => {
      const c = card.querySelector("canvas");
      if (!c) return;
      c.width = card.clientWidth || 160;
      c.height = card.clientHeight || 78;
      const isAct = card.dataset.key === activeBallKey;
      drawBallsScene(c.getContext("2d"), c.width, c.height, card.dataset.key, isAct ? tPhase : 0.6, false);
    });
    requestAnimationFrame(animLoop);
  }

  function chooseBall(el) {
    document.querySelectorAll(".ball-card").forEach(x => x.classList.remove("active"));
    el.classList.add("active");
    activeBallKey = el.dataset.key;
    activeBallTitle = el.dataset.title;
    ballPlaying = true;
    tPhase += 0.25;
    document.getElementById("activeBallLabel").innerText = "Активен: " + activeBallTitle;
    document.getElementById("prevBadge").innerText = `Фон: ${activeBallTitle} • ▶ Играет`;
    appendLog("Запущено видео нижнего фона: " + activeBallTitle);
  }

  function openView(id, dockEl) {
    document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
    document.getElementById(id).classList.add("active");
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.v === id));
    if (dockEl) {
      document.querySelectorAll(".dock-btn").forEach(d => d.classList.remove("active"));
      dockEl.classList.add("active");
    }
  }

  function appendLog(msg) {
    const b = document.getElementById("logBox");
    b.innerHTML += msg + "<br>";
    b.scrollTop = b.scrollHeight;
  }

  function syncPreview() {
    const share = parseFloat(document.getElementById("bgShare").value || "0.5");
    const topPct = Math.round((1 - share) * 100);
    document.getElementById("stTop").style.height = topPct + "%";

    const font = document.getElementById("fontFamily").value || "Impact";
    const fsizeRaw = parseInt(document.getElementById("fontSize").value || "44", 10);
    const prevPx = Math.max(10, Math.min(24, Math.round(fsizeRaw * 0.34)));
    const fcolor = document.getElementById("fontColor").value || "#ffffff";
    const bcolor = document.getElementById("boxColor").value || "#090c14";
    const useBox = document.getElementById("showTextBox").checked;

    const topT = document.getElementById("prevTopText");
    topT.style.display = document.getElementById("showTopText").checked ? "block" : "none";
    topT.innerText = document.getElementById("topText").value || "ЗАГОЛОВОК";
    topT.style.fontFamily = `'${font}', Arial, sans-serif`;
    topT.style.fontSize = prevPx + "px";
    topT.style.color = fcolor;
    topT.style.background = useBox ? bcolor : "transparent";

    const botT = document.getElementById("prevBotText");
    botT.style.display = document.getElementById("showBotText").checked ? "block" : "none";
    botT.innerText = document.getElementById("botText").value || "ПОДПИСЬ";
    botT.style.fontFamily = `'${font}', Arial, sans-serif`;
    botT.style.fontSize = prevPx + "px";
    botT.style.color = fcolor;
    botT.style.background = useBox ? bcolor : "transparent";

    const bpos = document.getElementById("bannerPos").value;
    const bscale = parseInt(document.getElementById("bannerScale").value || "65", 10);
    const bnr = document.getElementById("prevBanner");
    bnr.style.maxWidth = Math.min(92, Math.max(25, bscale)) + "%";
    if (bpos === "top") { bnr.style.top = "40px"; bnr.style.bottom = "auto"; }
    else if (bpos === "bottom") { bnr.style.top = "auto"; bnr.style.bottom = "40px"; }
    else { bnr.style.top = (topPct * 4.2 - 12) + "px"; bnr.style.bottom = "auto"; }
  }

  async function pickPath(kind) {
    const r = await fetch("/api/pick?kind=" + encodeURIComponent(kind));
    const d = await r.json();
    if (!d.path) return;
    if (kind === "video") { document.getElementById("videoSrc").value = d.path; fetchFrame(); }
    if (kind === "bg") { document.getElementById("bgFolder").value = d.path; }
    if (kind === "banner") { document.getElementById("bannerPath").value = d.path; }
    if (kind === "out") { document.getElementById("outFolder").value = d.path; }
  }

  async function fetchFrame() {
    const src = document.getElementById("videoSrc").value.trim();
    const bg = document.getElementById("bgFolder").value.trim();
    appendLog("Запрашиваю кадр для превью...");
    await fetch("/api/preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ videoSrc: src, bgFolder: bg })
    });
  }

  function getPayload() {
    return {
      videoSrc: document.getElementById("videoSrc").value.trim(),
      bgFolder: document.getElementById("bgFolder").value.trim(),
      ballPreset: activeBallKey,
      bannerPath: document.getElementById("bannerPath").value.trim(),
      outFolder: document.getElementById("outFolder").value.trim(),
      clipLen: parseInt(document.getElementById("clipLen").value || "30", 10),
      clipCount: parseInt(document.getElementById("clipCount").value || "5", 10),
      bgShare: parseFloat(document.getElementById("bgShare").value || "0.5"),
      momentMode: document.getElementById("momentMode").value,
      muteBg: document.getElementById("muteBg").checked,
      mirrorBg: document.getElementById("mirrorBg").checked,
      openOut: document.getElementById("openOut").checked,
      topText: document.getElementById("topText").value,
      botText: document.getElementById("botText").value,
      showTopText: document.getElementById("showTopText").checked,
      showBotText: document.getElementById("showBotText").checked,
      showTextBox: document.getElementById("showTextBox").checked,
      fontFamily: document.getElementById("fontFamily").value,
      fontSize: parseInt(document.getElementById("fontSize").value || "44", 10),
      fontColor: document.getElementById("fontColor").value,
      boxColor: document.getElementById("boxColor").value,
      bannerPos: document.getElementById("bannerPos").value,
      bannerScale: parseInt(document.getElementById("bannerScale").value || "65", 10),
      bannerAlpha: parseFloat(document.getElementById("bannerAlpha").value || "1.0"),
      resPreset: document.getElementById("resPreset").value,
      fpsVal: parseInt(document.getElementById("fpsVal").value || "30", 10),
      crfVal: parseInt(document.getElementById("crfVal").value || "20", 10),
      x264Preset: document.getElementById("x264Preset").value,
      audioBitrate: document.getElementById("audioBitrate").value,
      filePrefix: document.getElementById("filePrefix").value.trim() || "ae_clip"
    };
  }

  async function startRender() {
    await fetch("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(getPayload())
    });
  }

  async function poll() {
    try {
      const r = await fetch("/api/state");
      const s = await r.json();
      document.getElementById("statusChip").innerText = s.status;
      document.getElementById("stageTxt").innerText = s.stage;
      document.getElementById("pctTxt").innerText = s.pct + "%";
      document.getElementById("barFill").style.width = s.pct + "%";

      if (s.topImg) {
        const ti = document.getElementById("topImg");
        ti.src = "/preview_top.jpg?t=" + s.topImg;
        ti.style.display = "block";
        document.getElementById("topPh").style.display = "none";
      }
      if (s.botImg) {
        const bi = document.getElementById("botImg");
        bi.src = "/preview_bot.jpg?t=" + s.botImg;
        bi.style.display = "block";
      }
      if (s.logs && s.logs.length) {
        document.getElementById("logBox").innerHTML = s.logs.join("<br>");
      }
    } catch (e) {}
  }

  window.addEventListener("DOMContentLoaded", async () => {
    syncPreview();
    animLoop();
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
        yt_cmd = get_ytdlp_cmd()
        ff, _ = get_ffmpeg_paths()
        state.log("Запрашиваю поток через yt-dlp...")
        res = run_hidden(yt_cmd + ["-g", "-f", "best[ext=mp4]/best", "--no-warnings", src], timeout=35, text=True)
        if res.returncode == 0 and (res.stdout or "").strip():
            return res.stdout.strip().splitlines()[0]

        state.log("Скачиваю ролик во временный кэш через yt-dlp...")
        dl_out = os.path.join(state.temp_dir, "src_video.mp4")
        cmd_dl = yt_cmd + ["-f", "best[ext=mp4]/best", "--no-warnings", "-o", dl_out, src]
        if ff:
            cmd_dl.extend(["--ffmpeg-location", os.path.dirname(ff)])
        r2 = run_hidden(cmd_dl, timeout=180, text=True)
        if os.path.exists(dl_out) and os.path.getsize(dl_out) > 1024:
            return dl_out
        err_lines = ((r2.stderr or "") + "\n" + (res.stderr or "")).strip().splitlines()
        if err_lines:
            state.log(f"[yt-dlp] {err_lines[-1]}")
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
        out_jpg,
    ]
    run_hidden(cmd, timeout=25, text=False)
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
            state.log("Кадр видео загружен в превью.")
        else:
            state.log("Не удалось вытащить кадр — проверь ссылку или локальный файл.")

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
                state.log("Кадр из папки фонов загружен.")


def run_render_worker(state: StudioState, cfg: dict):
    if state.running:
        state.log("Рендер уже идёт.")
        return
    state.running = True
    try:
        state.status = "Рендер"
        state.pct = 5
        state.stage = "Подготовка..."

        raw_src = (cfg.get("videoSrc") or "").strip()
        bg_dir = (cfg.get("bgFolder") or "").strip()
        out_dir = (cfg.get("outFolder") or "").strip() or state.out_folder
        banner = (cfg.get("bannerPath") or "").strip()

        if not raw_src:
            state.log("[Ошибка] Вставь ссылку на видео или выбери файл.")
            return

        ff, fp = get_ffmpeg_paths()
        if not ff or not fp:
            state.log("[Ошибка] Не найден ffmpeg.exe или ffprobe.exe.")
            return

        media_ref = resolve_video_source(state, raw_src)
        if not media_ref:
            state.log("[Ошибка] Не удалось открыть источник видео.")
            return

        top_path = os.path.join(state.temp_dir, "preview_top.jpg")
        if capture_frame_jpg(media_ref, top_path, ff, w=480, h=480, seek=6.0):
            state.top_img_ver = str(time.time())

        clip_len = max(5, int(cfg.get("clipLen", 30)))
        clip_count = max(1, int(cfg.get("clipCount", 5)))
        mode = cfg.get("momentMode", "loud")

        state.pct = 20
        state.stage = "Поиск моментов..."
        if mode == "even":
            moments = find_moments_even(media_ref, fp, clip_len=clip_len, top_n=clip_count)
        else:
            moments = find_moments_energy(media_ref, ff, fp, clip_len=clip_len, top_n=clip_count)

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
        prefix = cfg.get("filePrefix", "ae_clip")

        share = max(0.25, min(0.75, float(cfg.get("bgShare", 0.5))))
        bot_h = int(out_h * share)
        bot_h -= bot_h % 2
        top_h = out_h - bot_h

        external_bgs = []
        if bg_dir and os.path.isdir(bg_dir):
            external_bgs = (
                glob.glob(os.path.join(bg_dir, "*.mp4"))
                + glob.glob(os.path.join(bg_dir, "*.mov"))
                + glob.glob(os.path.join(bg_dir, "*.mkv"))
            )

        balls_bg_path = None
        if not external_bgs:
            ball_key = cfg.get("ballPreset", "balls_neon")
            balls_bg_path = os.path.join(state.temp_dir, f"{ball_key}_{out_w}x{bot_h}.mp4")
            state.stage = "Генерация фона с шарами..."
            state.log(f"Генерирую видео нижнего фона с шарами ({ball_key})...")
            generate_balls_bg_video(ff, balls_bg_path, out_w, bot_h, fps, clip_len + 2, ball_key)

        font_file = find_font_file(cfg.get("fontFamily", "Impact"))
        fsize = max(18, min(110, int(cfg.get("fontSize", 44))))
        fcolor = (cfg.get("fontColor") or "#ffffff").replace("#", "0x")
        bcolor = (cfg.get("boxColor") or "#090c14").replace("#", "0x")
        use_box = bool(cfg.get("showTextBox", True))

        total = len(moments)
        for idx, start_sec in enumerate(moments, 1):
            if external_bgs:
                bg = random.choice(external_bgs)
                bg_dur = get_duration(bg, fp)
                bg_start = random.uniform(0, max(0.0, bg_dur - clip_len - 1)) if bg_dur > clip_len + 1 else 0.0
            else:
                bg = balls_bg_path
                bg_start = 0.0

            out_file = os.path.join(out_dir, f"{prefix}_{idx:02d}.mp4")
            state.stage = f"Рендер ролика {idx}/{total}..."
            state.log(f"[{idx}/{total}] Собираю {os.path.basename(out_file)}...")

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
                "-stream_loop", "-1", "-ss", str(bg_start), "-t", str(clip_len), "-i", bg,
            ]

            cur_label = "[base]"
            input_idx = 2

            if banner and os.path.exists(banner):
                bw = int(out_w * max(0.2, min(1.0, int(cfg.get("bannerScale", 65)) / 100.0)))
                alpha = max(0.1, min(1.0, float(cfg.get("bannerAlpha", 1.0))))
                bpos = cfg.get("bannerPos", "center")
                if bpos == "top":
                    y_expr = "120"
                elif bpos == "bottom":
                    y_expr = "H-h-180"
                else:
                    y_expr = f"{top_h}-h/2"
                cmd.extend(["-i", banner])
                nxt = f"[v{input_idx}]"
                fc += (
                    f";[{input_idx}:v]scale={bw}:-1,format=rgba,colorchannelmixer=aa={alpha:.2f}[bnr];"
                    f"{cur_label}[bnr]overlay=(W-w)/2:{y_expr}{nxt}"
                )
                cur_label = nxt
                input_idx += 1

            # Текстовые слои через drawtext (если доступен шрифт)
            if font_file:
                box_opts = f":box=1:boxcolor={bcolor}@0.75:boxborderw=10" if use_box else ""
                if cfg.get("showTopText") and (cfg.get("topText") or "").strip():
                    t_txt = escape_drawtext(cfg.get("topText").strip())
                    nxt = f"[v{input_idx}]"
                    fc += (
                        f";{cur_label}drawtext=fontfile='{font_file}':text='{t_txt}':"
                        f"fontcolor={fcolor}:fontsize={fsize}:x=(w-text_w)/2:y=36{box_opts}{nxt}"
                    )
                    cur_label = nxt
                    input_idx += 1

                if cfg.get("showBotText") and (cfg.get("botText") or "").strip():
                    b_txt = escape_drawtext(cfg.get("botText").strip())
                    nxt = f"[v{input_idx}]"
                    fc += (
                        f";{cur_label}drawtext=fontfile='{font_file}':text='{b_txt}':"
                        f"fontcolor={fcolor}:fontsize={fsize}:x=(w-text_w)/2:y=h-text_h-48{box_opts}{nxt}"
                    )
                    cur_label = nxt
                    input_idx += 1

            cmd.extend([
                "-filter_complex", fc,
                "-map", cur_label,
                "-map", "0:a?",
                "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                "-c:a", "aac", "-b:a", abit,
                "-shortest",
                out_file,
            ])

            proc = run_hidden(cmd, text=True)
            if proc.returncode != 0 or not os.path.exists(out_file) or os.path.getsize(out_file) < 1024:
                err_lines = (proc.stderr or "").strip().splitlines()
                err_msg = err_lines[-1] if err_lines else "Ошибка FFmpeg"
                state.log(f"[Ошибка клипа {idx}] {err_msg}")
            else:
                state.log(f"[OK] Готово: {os.path.basename(out_file)}")

            state.pct = 20 + int((idx / total) * 80)

        state.pct = 100
        state.stage = "Сборка завершена"
        state.status = "Готово"
        state.log(f"Все ролики сохранены в: {out_dir}")

        if cfg.get("openOut") and os.path.isdir(out_dir):
            try:
                os.startfile(out_dir)
            except Exception:
                pass
    except Exception as e:
        state.status = "Ошибка"
        state.log(f"[Ошибка] {e}")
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
                    chosen = filedialog.askopenfilename(parent=state.tk_root, filetypes=[("Video", "*.mp4 *.mov *.mkv *.avi *.webm")]) or ""
                elif kind == "banner":
                    chosen = filedialog.askopenfilename(parent=state.tk_root, filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")]) or ""
                elif kind in ("bg", "out"):
                    chosen = filedialog.askdirectory(parent=state.tk_root) or ""
                self._send_json({"path": chosen})
                return

            html = HTML_AE_BALLS_STUDIO.encode("utf-8")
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
                    daemon=True,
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
    temp_dir = tempfile.mkdtemp(prefix="ae_balls_studio_")
    state = StudioState(tk_root, temp_dir)

    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}"
    profile_dir = os.path.join(os.path.expanduser("~"), "AppData", "Local", "AECutStudio", "profile")

    threading.Thread(target=server.serve_forever, daemon=True).start()
    open_app_window(url, profile_dir)
    state.log("AE Motion Cut Studio запущена.")

    ctrl = tk.Toplevel(tk_root)
    ctrl.title("AE CUT // Сервис")
    ctrl.geometry("340x130")
    ctrl.configure(bg="#10141f")
    tk.Label(ctrl, text="AE CUT STUDIO активна", bg="#10141f", fg="#f1f5ff", font=("Segoe UI", 11, "bold")).pack(pady=(14, 4))
    tk.Label(ctrl, text="Закрой это окно для выхода.", bg="#10141f", fg="#8e98b3", font=("Segoe UI", 9)).pack()
    tk.Button(
        ctrl, text="Открыть окно снова", bg="#4f7cff", fg="#ffffff",
        relief="flat", padx=14, pady=6, cursor="hand2", command=lambda: open_app_window(url, profile_dir)
    ).pack(pady=10)
    ctrl.protocol("WM_DELETE_WINDOW", lambda: (server.shutdown(), tk_root.destroy()))
    tk_root.mainloop()


if __name__ == "__main__":
    main()
