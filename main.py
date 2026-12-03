import os
import sys
import json
import glob
import random
import shutil
import threading
import subprocess
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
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


def get_duration(video_path, ffprobe_bin):
    cmd = [
        ffprobe_bin, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(res.stdout.strip())
    except ValueError:
        return 0.0


def find_moments_energy(video_path, ffmpeg_bin, ffprobe_bin, clip_len=30, top_n=5):
    total_dur = get_duration(video_path, ffprobe_bin)
    if total_dur <= clip_len:
        return [0.0]

    cmd = [
        ffmpeg_bin, "-i", video_path,
        "-vn", "-ac", "1", "-ar", "8000",
        "-f", "s16le", "-"
    ]
    proc = subprocess.run(cmd, capture_output=True)
    audio = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32)

    sr = 8000
    total_secs = int(len(audio) // sr)
    if total_secs <= clip_len:
        return [0.0]

    sec_energy = np.array([
        np.mean(np.abs(audio[i * sr:(i + 1) * sr]))
        for i in range(total_secs)
    ])

    scores = []
    for start in range(0, total_secs - clip_len):
        scores.append((float(np.mean(sec_energy[start:start + clip_len])), start))
    scores.sort(reverse=True, key=lambda x: x[0])

    picked = []
    for _, st in scores:
        if all(abs(st - p) >= clip_len for p in picked):
            picked.append(float(st))
        if len(picked) >= top_n:
            break
    picked.sort()
    return picked if picked else [0.0]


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
            "--window-size=1280,840",
            "--disable-features=TranslateUI",
        ]
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    webbrowser.open(url)
    return False


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>STUDIO // Vertical Clips</title>
<style>
  :root {
    --bg: #06080d;
    --card: #101420;
    --card-2: #171c2c;
    --line: rgba(255,255,255,0.09);
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #7c5cff;
    --accent-2: #22d3ee;
    --ok: #22c55e;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: 'Segoe UI', Inter, Arial, sans-serif;
    min-height: 100vh; overflow-x: hidden; position: relative;
  }
  .glow-1 {
    position: fixed; top: -180px; left: -120px; width: 540px; height: 540px;
    background: radial-gradient(circle, rgba(124,92,255,0.32), transparent 70%);
    filter: blur(26px); pointer-events: none; z-index: 0;
    animation: drift 9s ease-in-out infinite alternate;
  }
  .glow-2 {
    position: fixed; bottom: -200px; right: -120px; width: 580px; height: 580px;
    background: radial-gradient(circle, rgba(34,211,238,0.22), transparent 70%);
    filter: blur(30px); pointer-events: none; z-index: 0;
    animation: drift 11s ease-in-out infinite alternate-reverse;
  }
  @keyframes drift {
    0% { transform: translate(0, 0) scale(1); }
    100% { transform: translate(35px, -25px) scale(1.08); }
  }
  .wrap {
    position: relative; z-index: 1;
    max-width: 1280px; margin: 0 auto; padding: 20px 24px 96px;
  }
  .topbar {
    display: flex; align-items: center; justify-content: space-between; margin-bottom: 18px;
  }
  .brand { display: flex; align-items: center; gap: 12px; font-size: 22px; font-weight: 800; }
  .logo-badge {
    width: 38px; height: 38px; border-radius: 12px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    display: grid; place-items: center; font-weight: 900; color: #06080d;
    box-shadow: 0 0 26px rgba(124,92,255,0.5);
  }
  .pill {
    background: rgba(255,255,255,0.06); border: 1px solid var(--line);
    padding: 7px 14px; border-radius: 999px; font-size: 12px; color: var(--muted);
  }
  .grid { display: grid; grid-template-columns: 1.45fr 1fr; gap: 18px; }
  @media (max-width: 960px) { .grid { grid-template-columns: 1fr; } }

  .card {
    background: linear-gradient(180deg, rgba(255,255,255,0.045), rgba(255,255,255,0.015));
    backdrop-filter: blur(14px);
    border: 1px solid var(--line); border-radius: 20px; padding: 18px; margin-bottom: 16px;
    box-shadow: 0 16px 38px rgba(0,0,0,0.48);
  }
  .card-title { font-size: 16px; font-weight: 700; margin: 0 0 6px; }
  .card-sub { font-size: 13px; color: var(--muted); margin: 0 0 14px; line-height: 1.45; }

  .input-line { display: flex; gap: 8px; margin-bottom: 10px; }
  input[type="text"], select, input[type="number"] {
    width: 100%; background: #090c13; border: 1px solid var(--line);
    color: var(--text); border-radius: 12px; padding: 10px 12px; font-size: 13px; outline: none;
  }
  input:focus, select:focus { border-color: var(--accent); }

  .btn {
    background: var(--card-2); border: 1px solid var(--line); color: var(--text);
    padding: 10px 14px; border-radius: 12px; font-size: 13px; font-weight: 600;
    cursor: pointer; white-space: nowrap;
  }
  .btn:hover { background: #22293f; }
  .btn-primary {
    width: 100%; padding: 14px 18px; border: none; border-radius: 14px;
    background: linear-gradient(135deg, var(--accent), #5b3df5 55%, var(--accent-2));
    color: #fff; font-size: 15px; font-weight: 800; letter-spacing: 0.4px;
    cursor: pointer; box-shadow: 0 8px 28px rgba(124,92,255,0.45);
  }

  .chips { display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 12px; }
  .chip {
    padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 600;
    background: var(--card-2); border: 1px solid var(--line); color: var(--muted); cursor: pointer;
  }
  .chip.active { background: var(--accent); color: #fff; border-color: transparent; }

  .bg-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 12px; }
  .bg-tile {
    height: 76px; border-radius: 14px; border: 1px solid var(--line); padding: 10px;
    display: flex; flex-direction: column; justify-content: flex-end; cursor: pointer;
    background: linear-gradient(135deg, #1b2236, #101420);
  }
  .bg-tile.selected { border-color: var(--accent-2); box-shadow: 0 0 18px rgba(34,211,238,0.25); }
  .bg-tile span { font-size: 12px; font-weight: 700; }
  .bg-tile small { font-size: 10px; color: var(--muted); }

  .row-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 10px; }
  .row-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-bottom: 10px; }
  label.lbl { display: block; font-size: 11px; color: var(--muted); margin-bottom: 5px; font-weight: 600; }

  .preview-box {
    width: 240px; height: 426px; margin: 0 auto 14px; border-radius: 22px;
    border: 2px solid rgba(255,255,255,0.14); overflow: hidden;
    display: flex; flex-direction: column; position: relative;
    background: #05070c; box-shadow: 0 18px 44px rgba(0,0,0,0.65);
  }
  .pv-top {
    background: linear-gradient(180deg, #1b2438, #111622);
    display: flex; align-items: center; justify-content: center; text-align: center;
    padding: 10px; font-size: 12px; font-weight: 700; color: #dbeafe;
  }
  .pv-bot {
    flex: 1; background: linear-gradient(180deg, #0d1320, #16102b);
    display: flex; align-items: center; justify-content: center; text-align: center;
    padding: 10px; font-size: 12px; font-weight: 700; color: #a5f3fc;
  }
  .pv-banner {
    position: absolute; left: 50%; transform: translateX(-50%);
    background: linear-gradient(90deg, var(--accent), var(--accent-2));
    color: #06080d; font-weight: 900; font-size: 11px;
    padding: 5px 14px; border-radius: 999px;
  }

  .pct-big { font-size: 32px; font-weight: 900; margin: 0; }
  .pct-sub { font-size: 12px; color: var(--muted); margin: 2px 0 12px; }
  .step-item {
    display: flex; align-items: center; justify-content: space-between;
    padding: 9px 12px; border-radius: 12px; background: rgba(255,255,255,0.025);
    border: 1px solid var(--line); margin-bottom: 7px; font-size: 13px;
  }
  .step-dot { width: 10px; height: 10px; border-radius: 50%; background: #334155; }
  .step-item.done .step-dot { background: var(--ok); }
  .step-item.active .step-dot { background: var(--accent-2); }

  .log {
    background: #070a10; border: 1px solid var(--line); border-radius: 12px;
    padding: 10px; height: 130px; overflow-y: auto;
    font-family: Consolas, monospace; font-size: 11px; color: #cbd5e1;
  }

  .dock {
    position: fixed; bottom: 14px; left: 50%; transform: translateX(-50%);
    background: rgba(15, 19, 30, 0.9); backdrop-filter: blur(18px);
    border: 1px solid rgba(255,255,255,0.12); border-radius: 20px;
    padding: 6px 10px; display: flex; gap: 6px; z-index: 20;
  }
  .dock-btn {
    background: transparent; border: none; color: var(--muted);
    padding: 8px 16px; border-radius: 14px; font-size: 12px; font-weight: 700; cursor: pointer;
  }
  .dock-btn.active { background: rgba(124,92,255,0.22); color: #fff; }
</style>
</head>
<body>
  <div class="glow-1"></div>
  <div class="glow-2"></div>

  <div class="wrap">
    <div class="topbar">
      <div class="brand">
        <div class="logo-badge">V</div>
        <span>STUDIO <span style="color:var(--muted);font-weight:500;font-size:14px;">// 9:16 Auto Clipper</span></span>
      </div>
      <div class="pill" id="statusPill">Готово к запуску</div>
    </div>

    <div class="grid">
      <div>
        <div class="card">
          <div class="card-title">Новый эфир / ролик</div>
          <div class="card-sub">Ссылка на видео или файл с ПК — нарежем на вертикальные ролики с фоном и баннером.</div>

          <div class="input-line">
            <input type="text" id="videoSrc" placeholder="Вставь ссылку на видео или путь к .mp4...">
            <button class="btn" onclick="pick('video')">Файл</button>
          </div>
          <div class="input-line">
            <input type="text" id="bgFolder" placeholder="Папка с нижними фоновыми видео (.mp4)...">
            <button class="btn" onclick="pick('bg')">Фоны</button>
          </div>
          <div class="input-line">
            <input type="text" id="bannerPath" placeholder="Баннер (.png) — логотип, плашка или промо...">
            <button class="btn" onclick="pick('banner')">Баннер</button>
          </div>
          <div class="input-line">
            <input type="text" id="outFolder" placeholder="Папка сохранения готовых роликов...">
            <button class="btn" onclick="pick('out')">Куда</button>
          </div>
        </div>

        <div class="card">
          <div class="card-title">Фон снизу, качество и параметры</div>
          <div class="card-sub">Выбери категорию фона, долю кадра, качество и длину нарезки.</div>

          <div class="chips" id="catChips">
            <div class="chip active" onclick="pickCat(this, 'Все')">Все</div>
            <div class="chip" onclick="pickCat(this, 'Залипательное')">Залипательное</div>
            <div class="chip" onclick="pickCat(this, 'GTA')">GTA</div>
            <div class="chip" onclick="pickCat(this, 'Minecraft')">Minecraft</div>
            <div class="chip" onclick="pickCat(this, 'Subway')">Subway</div>
          </div>

          <div class="bg-grid">
            <div class="bg-tile selected" onclick="selectTile(this, 'Спирали и неон')">
              <span>Спирали и неон</span><small>Залипательное</small>
            </div>
            <div class="bg-tile" onclick="selectTile(this, 'Ночной дрифт')">
              <span>Ночной дрифт</span><small>GTA</small>
            </div>
            <div class="bg-tile" onclick="selectTile(this, 'Паркур')">
              <span>Паркур</span><small>Minecraft</small>
            </div>
          </div>

          <div class="row-3">
            <div>
              <label class="lbl">Доля фона снизу</label>
              <select id="bgShare" onchange="updatePreview()">
                <option value="0.5" selected>50% (половина)</option>
                <option value="0.6">60%</option>
                <option value="0.7">70%</option>
              </select>
            </div>
            <div>
              <label class="lbl">Позиция баннера</label>
              <select id="bannerPos" onchange="updatePreview()">
                <option value="center" selected>На стыке</option>
                <option value="top">Сверху</option>
                <option value="bottom">Снизу</option>
              </select>
            </div>
            <div>
              <label class="lbl">Размер баннера (%)</label>
              <input type="number" id="bannerScale" value="65" min="25" max="95" onchange="updatePreview()">
            </div>
          </div>

          <div class="row-3">
            <div>
              <label class="lbl">Длина ролика (сек)</label>
              <input type="number" id="clipLen" value="30" min="10" max="120">
            </div>
            <div>
              <label class="lbl">Кол-во роликов</label>
              <input type="number" id="clipCount" value="5" min="1" max="20">
            </div>
            <div>
              <label class="lbl">Качество видео</label>
              <select id="quality">
                <option value="1080_high" selected>1080p Высокое</option>
                <option value="1080_fast">1080p Быстрое</option>
                <option value="720_fast">720p Лёгкое</option>
              </select>
            </div>
          </div>

          <div class="row-2">
            <div>
              <label class="lbl">Поиск моментов</label>
              <select id="momentMode">
                <option value="loud" selected>По громкости / пикам</option>
                <option value="even">Равномерно по видео</option>
              </select>
            </div>
            <div>
              <label class="lbl">Звук фона</label>
              <select id="muteBg">
                <option value="1" selected>Заглушить фон</option>
                <option value="0">Оставить тихо</option>
              </select>
            </div>
          </div>

          <button class="btn-primary" onclick="runBuild()">▶ НАРЕЗАТЬ РОЛИКИ</button>
        </div>
      </div>

      <div>
        <div class="card">
          <div class="card-title">Превью 9:16 и ход сборки</div>
          <div class="card-sub" id="previewCaption">Верх 50% • Низ 50% • Баннер: center</div>

          <div class="preview-box">
            <div class="pv-top" id="pvTop" style="height:50%;">ВИДЕО СВЕРХУ</div>
            <div class="pv-bot" id="pvBot">ФОН СНИЗУ</div>
            <div class="pv-banner" id="pvBanner" style="top:46%;">БАННЕР</div>
          </div>

          <div class="pct-big" id="pctText">0%</div>
          <div class="pct-sub" id="pctSub">Ожидание запуска</div>

          <div class="step-item" id="st_dl"><span>Источник / поток</span><div class="step-dot"></div></div>
          <div class="step-item" id="st_snd"><span>Анализ звука</span><div class="step-dot"></div></div>
          <div class="step-item" id="st_find"><span>Поиск моментов</span><div class="step-dot"></div></div>
          <div class="step-item" id="st_cut"><span>Нарезка и сборка 9:16</span><div class="step-dot"></div></div>
        </div>

        <div class="card">
          <div class="card-title">Лог</div>
          <div class="log" id="logBox"></div>
        </div>
      </div>
    </div>
  </div>

  <div class="dock">
    <button class="dock-btn active" onclick="setTab(this)">Эфиры</button>
    <button class="dock-btn" onclick="setTab(this)">Готовые</button>
    <button class="dock-btn" onclick="setTab(this)">Баннеры</button>
    <button class="dock-btn" onclick="setTab(this)">Настройки</button>
  </div>

<script>
  let selectedBgName = "Спирали и неон";

  function appendLog(msg) {
    const box = document.getElementById("logBox");
    box.innerHTML += msg + "<br>";
    box.scrollTop = box.scrollHeight;
  }

  function pickCat(el, cat) {
    document.querySelectorAll("#catChips .chip").forEach(c => c.classList.remove("active"));
    el.classList.add("active");
    appendLog("Категория фонов: " + cat);
  }

  function selectTile(el, name) {
    document.querySelectorAll(".bg-tile").forEach(t => t.classList.remove("selected"));
    el.classList.add("selected");
    selectedBgName = name;
    updatePreview();
  }

  function setTab(el) {
    document.querySelectorAll(".dock-btn").forEach(b => b.classList.remove("active"));
    el.classList.add("active");
  }

  function updatePreview() {
    const share = parseFloat(document.getElementById("bgShare").value || "0.5");
    const topPct = Math.round((1 - share) * 100);
    const pos = document.getElementById("bannerPos").value;
    const scale = parseInt(document.getElementById("bannerScale").value || "65", 10);

    document.getElementById("pvTop").style.height = topPct + "%";
    const bnr = document.getElementById("pvBanner");
    bnr.style.width = Math.min(92, Math.max(30, scale)) + "%";
    bnr.style.textAlign = "center";

    if (pos === "top") { bnr.style.top = "14px"; }
    else if (pos === "bottom") { bnr.style.top = "378px"; }
    else { bnr.style.top = (topPct * 4.26 - 14) + "px"; }

    document.getElementById("previewCaption").innerText =
      `Верх ${topPct}% • Низ ${Math.round(share*100)}% (${selectedBgName}) • Баннер: ${pos}`;
  }

  async function pick(kind) {
    const r = await fetch("/api/pick?kind=" + encodeURIComponent(kind));
    const data = await r.json();
    if (!data.path) return;
    if (kind === "video") document.getElementById("videoSrc").value = data.path;
    if (kind === "bg") document.getElementById("bgFolder").value = data.path;
    if (kind === "banner") document.getElementById("bannerPath").value = data.path;
    if (kind === "out") document.getElementById("outFolder").value = data.path;
  }

  async function runBuild() {
    const payload = {
      videoSrc: document.getElementById("videoSrc").value.trim(),
      bgFolder: document.getElementById("bgFolder").value.trim(),
      bannerPath: document.getElementById("bannerPath").value.trim(),
      outFolder: document.getElementById("outFolder").value.trim(),
      bgShare: parseFloat(document.getElementById("bgShare").value || "0.5"),
      bannerPos: document.getElementById("bannerPos").value,
      bannerScale: parseInt(document.getElementById("bannerScale").value || "65", 10),
      clipLen: parseInt(document.getElementById("clipLen").value || "30", 10),
      clipCount: parseInt(document.getElementById("clipCount").value || "5", 10),
      quality: document.getElementById("quality").value,
      momentMode: document.getElementById("momentMode").value
    };
    await fetch("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
  }

  async function pollState() {
    try {
      const r = await fetch("/api/state");
      const s = await r.json();
      document.getElementById("statusPill").innerText = s.status;
      document.getElementById("pctText").innerText = s.pct + "%";
      document.getElementById("pctSub").innerText = s.sub;
      for (const k of ["st_dl", "st_snd", "st_find", "st_cut"]) {
        const el = document.getElementById(k);
        el.classList.remove("done", "active");
        if (s.steps[k]) el.classList.add(s.steps[k]);
      }
      if (s.logs && s.logs.length) {
        document.getElementById("logBox").innerHTML = s.logs.join("<br>");
      }
    } catch (e) {}
  }

  window.addEventListener("DOMContentLoaded", async () => {
    updatePreview();
    const r = await fetch("/api/state");
    const s = await r.json();
    if (s.outFolder && !document.getElementById("outFolder").value) {
      document.getElementById("outFolder").value = s.outFolder;
    }
    setInterval(pollState, 600);
  });
</script>
</body>
</html>
"""


class AppState:
    def __init__(self, tk_root):
        self.tk_root = tk_root
        self.status = "Готово к запуску"
        self.pct = 0
        self.sub = "Ожидание запуска"
        self.steps = {"st_dl": "", "st_snd": "", "st_find": "", "st_cut": ""}
        self.logs = []
        self.out_folder = os.path.join(os.path.expanduser("~"), "Desktop", "VerticalClips_Studio")
        self.running = False

    def log(self, msg):
        self.logs.append(str(msg))

    def to_dict(self):
        return {
            "status": self.status,
            "pct": self.pct,
            "sub": self.sub,
            "steps": self.steps,
            "logs": self.logs[-120:],
            "outFolder": self.out_folder,
        }


def run_cut_job(state: AppState, cfg: dict):
    if state.running:
        return
    state.running = True
    try:
        state.status = "В работе"
        state.steps = {"st_dl": "active", "st_snd": "", "st_find": "", "st_cut": ""}
        state.pct = 10
        state.sub = "Подготовка источника..."

        src = cfg.get("videoSrc", "")
        bg_dir = cfg.get("bgFolder", "")
        out_dir = cfg.get("outFolder", "") or state.out_folder
        banner = cfg.get("bannerPath", "")

        if not src:
            state.log("[Ошибка] Укажи ссылку или путь к видео.")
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
            state.log("[Ошибка] В папке фонов нет видеофайлов.")
            return

        ff, fp = get_ffmpeg_paths()
        if not ff or not fp:
            state.log("[Ошибка] Не найден ffmpeg.exe / ffprobe.exe.")
            return

        media_ref = src
        if not os.path.exists(src) and (src.startswith("http://") or src.startswith("https://")):
            ytdlp = shutil.which("yt-dlp")
            if ytdlp:
                state.log("Получаю поток через yt-dlp...")
                res = subprocess.run([ytdlp, "-g", "-f", "best[ext=mp4]/best", src], capture_output=True, text=True, timeout=30)
                if res.returncode == 0 and res.stdout.strip():
                    media_ref = res.stdout.strip().splitlines()[0]

        state.steps["st_dl"] = "done"
        state.steps["st_snd"] = "active"
        state.pct = 25
        state.sub = "Анализ звука..."

        clip_len = max(5, int(cfg.get("clipLen", 30)))
        clip_count = max(1, int(cfg.get("clipCount", 5)))

        state.steps["st_snd"] = "done"
        state.steps["st_find"] = "active"
        state.pct = 40
        state.sub = "Поиск моментов..."

        if cfg.get("momentMode") == "even":
            dur = get_duration(media_ref, fp)
            if dur <= clip_len or clip_count <= 1:
                moments = [0.0]
            else:
                step = (dur - clip_len) / (clip_count - 1)
                moments = [round(i * step, 2) for i in range(clip_count)]
        else:
            moments = find_moments_energy(media_ref, ff, fp, clip_len=clip_len, top_n=clip_count)

        state.steps["st_find"] = "done"
        state.steps["st_cut"] = "active"
        state.log(f"Найдено моментов: {len(moments)} -> {[int(m) for m in moments]}")

        os.makedirs(out_dir, exist_ok=True)
        q = cfg.get("quality", "1080_high")
        if q == "720_fast":
            out_w, out_h, crf, preset = 720, 1280, "24", "veryfast"
        elif q == "1080_fast":
            out_w, out_h, crf, preset = 1080, 1920, "22", "veryfast"
        else:
            out_w, out_h, crf, preset = 1080, 1920, "19", "fast"

        share = max(0.25, min(0.75, float(cfg.get("bgShare", 0.5))))
        bot_h = int(out_h * share)
        bot_h -= bot_h % 2
        top_h = out_h - bot_h

        total = len(moments)
        for idx, start_sec in enumerate(moments, 1):
            bg = random.choice(bgs)
            bg_dur = get_duration(bg, fp)
            bg_start = random.uniform(0, max(0.0, bg_dur - clip_len - 1)) if bg_dur > clip_len + 1 else 0.0
            out_file = os.path.join(out_dir, f"clip_{idx:02d}.mp4")

            state.log(f"[{idx}/{total}] Сборка {os.path.basename(out_file)}...")

            fc = (
                f"[0:v]scale={out_w}:{top_h}:force_original_aspect_ratio=increase,crop={out_w}:{top_h}[top];"
                f"[1:v]scale={out_w}:{bot_h}:force_original_aspect_ratio=increase,crop={out_w}:{bot_h}[bot];"
                f"[top][bot]vstack=inputs=2[base]"
            )
            cmd = [
                ff, "-y",
                "-ss", str(start_sec), "-t", str(clip_len), "-i", media_ref,
                "-ss", str(bg_start), "-t", str(clip_len), "-i", bg
            ]

            if banner and os.path.exists(banner):
                bw = int(out_w * max(0.25, min(0.95, int(cfg.get("bannerScale", 65)) / 100.0)))
                pos = cfg.get("bannerPos", "center")
                if pos == "top":
                    y_expr = "110"
                elif pos == "bottom":
                    y_expr = "H-h-160"
                else:
                    y_expr = f"{top_h}-h/2"
                cmd.extend(["-i", banner])
                fc += f";[2:v]scale={bw}:-1[bnr];[base][bnr]overlay=(W-w)/2:{y_expr}[outv]"
                vmap = "[outv]"
            else:
                vmap = "[base]"

            cmd.extend([
                "-filter_complex", fc,
                "-map", vmap,
                "-map", "0:a?",
                "-c:v", "libx264", "-preset", preset, "-crf", crf,
                "-c:a", "aac", "-b:a", "192k",
                "-shortest",
                out_file
            ])
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            state.pct = 40 + int((idx / total) * 60)
            state.sub = f"Готово {idx} из {total}"

        state.steps["st_cut"] = "done"
        state.pct = 100
        state.sub = "Все ролики собраны!"
        state.status = "Готово"
        state.log(f"ГОТОВО! Сохранено в: {out_dir}")
    except Exception as e:
        state.log(f"[Ошибка] {e}")
    finally:
        state.running = False


def make_handler(state: AppState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == "/api/state":
                self._send_json(state.to_dict())
                return
            if parsed.path == "/api/pick":
                qs = dict(q.split("=", 1) for q in parsed.query.split("&") if "=" in q)
                kind = qs.get("kind", "video")
                chosen = ""
                if kind == "video":
                    chosen = filedialog.askopenfilename(parent=state.tk_root, filetypes=[("Video", "*.mp4 *.mov *.mkv *.avi *.webm")]) or ""
                elif kind == "banner":
                    chosen = filedialog.askopenfilename(parent=state.tk_root, filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")]) or ""
                elif kind in ("bg", "out"):
                    chosen = filedialog.askdirectory(parent=state.tk_root) or ""
                self._send_json({"path": chosen})
                return

            html = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)

        def do_POST(self):
            parsed = urlparse(self.path)
            if parsed.path == "/api/start":
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                cfg = json.loads(raw or "{}")
                threading.Thread(target=run_cut_job, args=(state, cfg), daemon=True).start()
                self._send_json({"ok": True})
                return
            self._send_json({"ok": False}, code=404)

    return Handler


def main():
    tk_root = tk.Tk()
    tk_root.withdraw()
    state = AppState(tk_root)

    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}"
    profile_dir = os.path.join(os.path.expanduser("~"), "AppData", "Local", "VerticalCutStudio", "app_profile")

    threading.Thread(target=server.serve_forever, daemon=True).start()
    opened_app = open_app_window(url, profile_dir)
    state.log("Запущено как отдельное окно приложения." if opened_app else f"Открыто в браузере: {url}")

    ctrl = tk.Toplevel(tk_root)
    ctrl.title("STUDIO // Модуль программы")
    ctrl.geometry("360x145")
    ctrl.configure(bg="#101420")
    tk.Label(ctrl, text="STUDIO запущена в режиме окна", bg="#101420", fg="#f8fafc", font=("Segoe UI", 11, "bold")).pack(pady=(16, 4))
    tk.Label(ctrl, text="Закрой это окно, чтобы остановить движок.", bg="#101420", fg="#94a3b8", font=("Segoe UI", 9)).pack()
    tk.Button(
        ctrl, text="Открыть окно снова", bg="#7c5cff", fg="#ffffff",
        relief="flat", padx=14, pady=6, cursor="hand2", command=lambda: open_app_window(url, profile_dir)
    ).pack(pady=12)
    ctrl.protocol("WM_DELETE_WINDOW", lambda: (server.shutdown(), tk_root.destroy()))
    tk_root.mainloop()


if __name__ == "__main__":
    main()
