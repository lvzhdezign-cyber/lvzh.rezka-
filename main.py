import os
import sys


def _fix_tkinter_env():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    search_roots = [
        base,
        os.path.join(base, "_internal"),
        os.path.join(base, "_tcl_data"),
        os.path.join(base, "lib"),
    ]
    for root_dir in search_roots:
        if not os.path.isdir(root_dir):
            continue
        try:
            entries = os.listdir(root_dir)
        except OSError:
            continue
        for name in entries:
            full = os.path.join(root_dir, name)
            if not os.path.isdir(full):
                continue
            low = name.lower()
            if low.startswith("tcl") and os.path.exists(os.path.join(full, "init.tcl")):
                os.environ.setdefault("TCL_LIBRARY", full)
            if low.startswith("tk") and os.path.exists(os.path.join(full, "tk.tcl")):
                os.environ.setdefault("TK_LIBRARY", full)


_fix_tkinter_env()

import glob
import math
import random
import shutil
import threading
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import numpy as np


def get_ffmpeg_paths():
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    candidates_ffmpeg = [
        os.path.join(base_dir, "ffmpeg.exe"),
        os.path.join(base_dir, "_internal", "ffmpeg.exe"),
        shutil.which("ffmpeg"),
    ]
    candidates_ffprobe = [
        os.path.join(base_dir, "ffprobe.exe"),
        os.path.join(base_dir, "_internal", "ffprobe.exe"),
        shutil.which("ffprobe"),
    ]

    ffmpeg_bin = next((p for p in candidates_ffmpeg if p and os.path.exists(p)), None)
    ffprobe_bin = next((p for p in candidates_ffprobe if p and os.path.exists(p)), None)
    return ffmpeg_bin, ffprobe_bin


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


def find_moments_by_energy(video_path, ffmpeg_bin, ffprobe_bin, clip_len=30, top_n=3):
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

    window_scores = []
    for start in range(0, total_secs - clip_len):
        score = float(np.mean(sec_energy[start:start + clip_len]))
        window_scores.append((score, start))

    window_scores.sort(reverse=True, key=lambda x: x[0])

    selected = []
    for _, start in window_scores:
        if all(abs(start - s) >= clip_len for s in selected):
            selected.append(float(start))
        if len(selected) >= top_n:
            break

    selected.sort()
    return selected if selected else [0.0]


def find_moments_evenly(video_path, ffprobe_bin, clip_len=30, top_n=3):
    total_dur = get_duration(video_path, ffprobe_bin)
    if total_dur <= clip_len or top_n <= 1:
        return [0.0]
    max_start = max(0.0, total_dur - clip_len)
    if top_n == 1:
        return [0.0]
    step = max_start / (top_n - 1)
    return [round(i * step, 2) for i in range(top_n)]


class NeonStudioApp:
    BG_MAIN = "#090D16"
    BG_CARD = "#111827"
    BG_CARD_ALT = "#172033"
    BG_INPUT = "#0D1320"
    BORDER = "#243049"
    ACCENT = "#7C3AED"
    ACCENT_HOVER = "#8B5CF6"
    SUCCESS = "#10B981"
    SUCCESS_HOVER = "#059669"
    TEXT_MAIN = "#F8FAFC"
    TEXT_MUTED = "#94A3B8"

    def __init__(self, root):
        self.root = root
        self.root.title("CLIPFORGE STUDIO // Вертикальный монтаж 9:16 & Баннеры")
        self.root.configure(bg=self.BG_MAIN)

        self.is_fullscreen = True
        self.root.attributes("-fullscreen", True)
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", lambda e: self.set_fullscreen(False))

        self.video_path = tk.StringVar()
        self.bg_folder = tk.StringVar()
        self.out_folder = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Desktop", "ClipForge_Output"))
        self.banners_list = []

        self.clip_len = tk.IntVar(value=30)
        self.clip_count = tk.IntVar(value=3)
        self.moment_mode = tk.StringVar(value="По громкости (хиты)")
        self.banner_pos = tk.StringVar(value="Центр стыка")
        self.banner_scale_pct = tk.IntVar(value=68)
        self.banner_alpha = tk.DoubleVar(value=1.0)
        self.banner_cycle = tk.StringVar(value="Случайный баннер")
        self.render_preset = tk.StringVar(value="Баланс (быстро + чётко)")
        self.mute_bg = tk.BooleanVar(value=True)

        self.is_running = False
        self.anim_phase = 0.0
        self.progress_val = 0.0
        self.status_text = tk.StringVar(value="ГОТОВ К РАБОТЕ")

        self._setup_styles()
        self._build_layout()
        self._update_preview()
        self._animate_loop()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Studio.TCombobox",
            fieldbackground=self.BG_INPUT,
            background=self.BG_CARD_ALT,
            foreground=self.TEXT_MAIN,
            arrowcolor=self.TEXT_MAIN,
            bordercolor=self.BORDER,
            lightcolor=self.BG_CARD_ALT,
            darkcolor=self.BG_CARD_ALT,
            padding=6
        )
        style.map(
            "Studio.TCombobox",
            fieldbackground=[("readonly", self.BG_INPUT)],
            selectbackground=[("readonly", self.ACCENT)],
            selectforeground=[("readonly", "#FFFFFF")]
        )

    def set_fullscreen(self, state):
        self.is_fullscreen = state
        self.root.attributes("-fullscreen", self.is_fullscreen)
        if not self.is_fullscreen:
            self.root.geometry("1280x800")

    def toggle_fullscreen(self, event=None):
        self.set_fullscreen(not self.is_fullscreen)

    def _build_layout(self):
        header = tk.Frame(self.root, bg=self.BG_CARD, height=64, highlightbackground=self.BORDER, highlightthickness=1)
        header.pack(fill="x", padx=16, pady=(14, 10))
        header.pack_propagate(False)

        brand_left = tk.Frame(header, bg=self.BG_CARD)
        brand_left.pack(side="left", padx=18)

        tk.Label(
            brand_left, text="CLIPFORGE", bg=self.BG_CARD, fg="#A78BFA",
            font=("Segoe UI", 16, "bold")
        ).pack(side="left")
        tk.Label(
            brand_left, text=" STUDIO 9:16", bg=self.BG_CARD, fg=self.TEXT_MAIN,
            font=("Segoe UI", 16, "bold")
        ).pack(side="left")
        tk.Label(
            brand_left, text="   AUTO-CUTTER & BANNER ENGINE", bg=self.BG_CARD, fg=self.TEXT_MUTED,
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", pady=(4, 0))

        header_right = tk.Frame(header, bg=self.BG_CARD)
        header_right.pack(side="right", padx=18)

        self.status_badge = tk.Label(
            header_right, textvariable=self.status_text, bg="#1E293B", fg="#34D399",
            font=("Segoe UI", 9, "bold"), padx=12, pady=5
        )
        self.status_badge.pack(side="left", padx=(0, 10))

        tk.Button(
            header_right, text="⛶ Весь экран (F11)", bg=self.BG_CARD_ALT, fg=self.TEXT_MAIN,
            activebackground=self.ACCENT, activeforeground="#FFFFFF", relief="flat",
            font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2",
            command=self.toggle_fullscreen
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            header_right, text="✕ Выход", bg="#2A1420", fg="#FDA4AF",
            activebackground="#BE123C", activeforeground="#FFFFFF", relief="flat",
            font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2",
            command=self.root.destroy
        ).pack(side="left")

        body = tk.Frame(self.root, bg=self.BG_MAIN)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        left_col = tk.Frame(body, bg=self.BG_MAIN)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        right_col = tk.Frame(body, bg=self.BG_MAIN)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        card_files = self._make_card(left_col, "01 / ИСХОДНИКИ И ПАПКИ")
        card_files.pack(fill="x", pady=(0, 10))

        self._add_path_row(card_files, "Исходное видео", self.video_path, self.pick_video, "Файл")
        self._add_path_row(card_files, "Папка фонов (.mp4)", self.bg_folder, self.pick_bg_folder, "Папка")
        self._add_path_row(card_files, "Папка вывода", self.out_folder, self.pick_out_folder, "Папка")

        bnr_row = tk.Frame(card_files, bg=self.BG_CARD)
        bnr_row.pack(fill="x", padx=14, pady=(4, 12))

        tk.Label(
            bnr_row, text="Баннеры (.png)", bg=self.BG_CARD, fg=self.TEXT_MUTED,
            font=("Segoe UI", 10, "bold"), width=18, anchor="w"
        ).pack(side="left")

        self.banner_count_lbl = tk.Label(
            bnr_row, text="Не выбраны (можно добавить 1 или несколько PNG)",
            bg=self.BG_INPUT, fg=self.TEXT_MAIN, font=("Segoe UI", 9),
            anchor="w", padx=10, pady=7
        )
        self.banner_count_lbl.pack(side="left", fill="x", expand=True, padx=(0, 8))

        tk.Button(
            bnr_row, text="+ Баннеры", bg=self.ACCENT, fg="#FFFFFF",
            activebackground=self.ACCENT_HOVER, activeforeground="#FFFFFF", relief="flat",
            font=("Segoe UI", 9, "bold"), padx=12, pady=6, cursor="hand2",
            command=self.add_banners
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            bnr_row, text="Очистить", bg=self.BG_CARD_ALT, fg=self.TEXT_MUTED,
            activebackground="#334155", activeforeground="#FFFFFF", relief="flat",
            font=("Segoe UI", 9, "bold"), padx=10, pady=6, cursor="hand2",
            command=self.clear_banners
        ).pack(side="left")

        card_cfg = self._make_card(left_col, "02 / ПАРАМЕТРЫ НАРЕЗКИ, БАННЕРА И РЕНДЕРА")
        card_cfg.pack(fill="both", expand=True, pady=(0, 10))

        grid_opts = tk.Frame(card_cfg, bg=self.BG_CARD)
        grid_opts.pack(fill="x", padx=14, pady=8)
        for c in range(4):
            grid_opts.columnconfigure(c, weight=1)

        self._add_spin_box(grid_opts, "Длина клипа (сек)", self.clip_len, 10, 120, 0, 0)
        self._add_spin_box(grid_opts, "Кол-во клипов", self.clip_count, 1, 25, 0, 1)
        self._add_spin_box(grid_opts, "Размер баннера (%)", self.banner_scale_pct, 25, 95, 0, 2, on_change=self._update_preview)
        self._add_spin_box(grid_opts, "Прозрачность (0.2-1.0)", self.banner_alpha, 0.2, 1.0, 0, 3, step=0.1, is_float=True)

        self._add_combo_box(
            grid_opts, "Поиск моментов", self.moment_mode,
            ["По громкости (хиты)", "Равномерно по видео"], 1, 0
        )
        self._add_combo_box(
            grid_opts, "Позиция баннера", self.banner_pos,
            ["Центр стыка", "Верх", "Низ", "Верхний угол", "Нижний угол"], 1, 1,
            on_change=self._update_preview
        )
        self._add_combo_box(
            grid_opts, "Режим баннеров", self.banner_cycle,
            ["Случайный баннер", "По очереди"], 1, 2
        )
        self._add_combo_box(
            grid_opts, "Качество / скорость", self.render_preset,
            ["Быстро", "Баланс (быстро + чётко)", "Чётко (медленнее)"], 1, 3
        )

        bottom_bar = tk.Frame(card_cfg, bg=self.BG_CARD)
        bottom_bar.pack(fill="x", padx=14, pady=(10, 14))

        tk.Checkbutton(
            bottom_bar, text="Заглушить звук нижнего фона (рекомендуется)",
            variable=self.mute_bg, bg=self.BG_CARD, fg=self.TEXT_MAIN,
            selectcolor=self.BG_INPUT, activebackground=self.BG_CARD,
            activeforeground="#FFFFFF", font=("Segoe UI", 10)
        ).pack(side="left")

        self.start_btn = tk.Button(
            bottom_bar, text="▶  ЗАПУСТИТЬ СБОРКУ 9:16",
            bg=self.SUCCESS, fg="#FFFFFF", activebackground=self.SUCCESS_HOVER,
            activeforeground="#FFFFFF", relief="flat", font=("Segoe UI", 11, "bold"),
            padx=24, pady=12, cursor="hand2", command=self.start_processing
        )
        self.start_btn.pack(side="right")

        preview_card = self._make_card(right_col, "03 / ПРЕВЬЮ КАДРА 9:16 & ПУЛЬС РЕНДЕРА")
        preview_card.pack(fill="x", pady=(0, 10))

        top_right_inner = tk.Frame(preview_card, bg=self.BG_CARD)
        top_right_inner.pack(fill="x", padx=14, pady=10)

        self.preview_canvas = tk.Canvas(
            top_right_inner, width=162, height=288, bg="#05080F",
            highlightbackground="#334155", highlightthickness=2
        )
        self.preview_canvas.pack(side="left", padx=(0, 14))

        wave_panel = tk.Frame(top_right_inner, bg=self.BG_CARD)
        wave_panel.pack(side="left", fill="both", expand=True)

        tk.Label(
            wave_panel, text="АКТИВНОСТЬ ДВИЖКА", bg=self.BG_CARD, fg=self.TEXT_MUTED,
            font=("Segoe UI", 9, "bold"), anchor="w"
        ).pack(fill="x")

        self.wave_canvas = tk.Canvas(
            wave_panel, height=130, bg=self.BG_INPUT,
            highlightbackground=self.BORDER, highlightthickness=1
        )
        self.wave_canvas.pack(fill="x", pady=(6, 12))

        self.prog_label = tk.Label(
            wave_panel, text="Прогресс: 0%", bg=self.BG_CARD, fg=self.TEXT_MAIN,
            font=("Segoe UI", 10, "bold"), anchor="w"
        )
        self.prog_label.pack(fill="x")

        self.prog_canvas = tk.Canvas(
            wave_panel, height=18, bg=self.BG_INPUT,
            highlightbackground=self.BORDER, highlightthickness=1
        )
        self.prog_canvas.pack(fill="x", pady=(6, 10))

        tk.Label(
            wave_panel,
            text="Совет: нажми F11 для переключения\nполноэкранного режима.",
            bg=self.BG_CARD, fg=self.TEXT_MUTED, font=("Segoe UI", 9),
            justify="left", anchor="w"
        ).pack(fill="x", pady=(6, 0))

        log_card = self._make_card(right_col, "04 / КОНСОЛЬ ВЫПОЛНЕНИЯ")
        log_card.pack(fill="both", expand=True)

        self.log_box = tk.Text(
            log_card, bg="#060911", fg="#E2E8F0", insertbackground="#FFFFFF",
            relief="flat", font=("Consolas", 9), state="disabled", padx=10, pady=8
        )
        self.log_box.pack(fill="both", expand=True, padx=12, pady=(6, 12))

    def _make_card(self, parent, title):
        frame = tk.Frame(
            parent, bg=self.BG_CARD, highlightbackground=self.BORDER, highlightthickness=1
        )
        tk.Label(
            frame, text=title, bg=self.BG_CARD, fg="#A78BFA",
            font=("Segoe UI", 9, "bold"), anchor="w"
        ).pack(fill="x", padx=14, pady=(10, 4))
        return frame

    def _add_path_row(self, parent, label, var, cmd, btn_text):
        row = tk.Frame(parent, bg=self.BG_CARD)
        row.pack(fill="x", padx=14, pady=4)
        tk.Label(
            row, text=label, bg=self.BG_CARD, fg=self.TEXT_MUTED,
            font=("Segoe UI", 10, "bold"), width=18, anchor="w"
        ).pack(side="left")
        tk.Entry(
            row, textvariable=var, bg=self.BG_INPUT, fg=self.TEXT_MAIN,
            insertbackground="#FFFFFF", relief="flat", font=("Segoe UI", 9)
        ).pack(side="left", fill="x", expand=True, padx=(0, 8), ipady=6)
        tk.Button(
            row, text=btn_text, bg=self.BG_CARD_ALT, fg=self.TEXT_MAIN,
            activebackground=self.ACCENT, activeforeground="#FFFFFF", relief="flat",
            font=("Segoe UI", 9, "bold"), padx=14, pady=6, cursor="hand2", command=cmd
        ).pack(side="right")

    def _add_spin_box(self, parent, label, var, min_v, max_v, r, c, step=1, is_float=False, on_change=None):
        box = tk.Frame(parent, bg=self.BG_CARD)
        box.grid(row=r, column=c, sticky="ew", padx=5, pady=5)
        tk.Label(box, text=label, bg=self.BG_CARD, fg=self.TEXT_MUTED, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
        sp = tk.Spinbox(
            box, from_=min_v, to=max_v, increment=step, textvariable=var,
            bg=self.BG_INPUT, fg=self.TEXT_MAIN, buttonbackground=self.BG_CARD_ALT,
            relief="flat", font=("Segoe UI", 10, "bold"), width=10,
            command=on_change if on_change else None
        )
        sp.pack(fill="x", pady=(4, 0), ipady=4)

    def _add_combo_box(self, parent, label, var, values, r, c, on_change=None):
        box = tk.Frame(parent, bg=self.BG_CARD)
        box.grid(row=r, column=c, sticky="ew", padx=5, pady=5)
        tk.Label(box, text=label, bg=self.BG_CARD, fg=self.TEXT_MUTED, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
        cb = ttk.Combobox(
            box, textvariable=var, values=values, state="readonly", style="Studio.TCombobox"
        )
        cb.pack(fill="x", pady=(4, 0))
        if on_change:
            cb.bind("<<ComboboxSelected>>", lambda e: on_change())

    def _update_preview(self):
        c = self.preview_canvas
        c.delete("all")
        w, h = 162, 288
        half_h = h // 2

        c.create_rectangle(0, 0, w, half_h, fill="#1E293B", outline="")
        c.create_text(w // 2, half_h // 2, text="ВЕРХ: ВИДЕО\n(1080x960)", fill="#E2E8F0", font=("Segoe UI", 9, "bold"))

        c.create_rectangle(0, half_h, w, h, fill="#0F172A", outline="")
        c.create_text(w // 2, half_h + half_h // 2, text="НИЗ: ФОН\n(1080x960)", fill="#94A3B8", font=("Segoe UI", 9, "bold"))

        c.create_line(0, half_h, w, half_h, fill="#7C3AED", width=2)

        scale = max(0.25, min(0.95, self.banner_scale_pct.get() / 100.0))
        bw = int(w * scale)
        bh = 28
        pos = self.banner_pos.get()

        if pos == "Верх":
            bx = (w - bw) // 2
            by = 14
        elif pos == "Низ":
            bx = (w - bw) // 2
            by = h - bh - 18
        elif pos == "Верхний угол":
            bx = 10
            by = 14
        elif pos == "Нижний угол":
            bx = 10
            by = h - bh - 18
        else:
            bx = (w - bw) // 2
            by = half_h - bh // 2

        label_bnr = f"БАННЕР ({len(self.banners_list)})" if self.banners_list else "БАННЕР"
        c.create_rectangle(bx, by, bx + bw, by + bh, fill="#7C3AED", outline="#DDD6FE", width=1)
        c.create_text(bx + bw // 2, by + bh // 2, text=label_bnr, fill="#FFFFFF", font=("Segoe UI", 8, "bold"))

    def _animate_loop(self):
        self.anim_phase += 0.14 if self.is_running else 0.04

        wc = self.wave_canvas
        wc.delete("all")
        ww = max(200, wc.winfo_width())
        wh = max(80, wc.winfo_height())
        mid_y = wh // 2

        amp = 36 if self.is_running else 9
        color_wave = "#10B981" if self.is_running else "#6366F1"

        points = []
        for x in range(0, ww, 6):
            freq = 0.045 if self.is_running else 0.025
            y = mid_y + math.sin(x * freq + self.anim_phase) * amp * math.cos(x * 0.012 - self.anim_phase * 0.5)
            points.extend([x, y])

        if len(points) >= 4:
            wc.create_line(points, fill=color_wave, width=2.5, smooth=True)

        pc = self.prog_canvas
        pc.delete("all")
        pw = max(100, pc.winfo_width())
        ph = max(12, pc.winfo_height())
        fill_w = int(pw * max(0.0, min(1.0, self.progress_val)))
        if fill_w > 0:
            pc.create_rectangle(0, 0, fill_w, ph, fill="#7C3AED", outline="")
        self.prog_label.config(text=f"Прогресс: {int(self.progress_val * 100)}%")

        self.root.after(40, self._animate_loop)

    def log(self, text):
        self.log_box.config(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    def pick_video(self):
        p = filedialog.askopenfilename(filetypes=[("Video files", "*.mp4 *.mov *.mkv *.avi *.webm")])
        if p:
            self.video_path.set(p)

    def pick_bg_folder(self):
        p = filedialog.askdirectory()
        if p:
            self.bg_folder.set(p)

    def pick_out_folder(self):
        p = filedialog.askdirectory()
        if p:
            self.out_folder.set(p)

    def add_banners(self):
        files = filedialog.askopenfilenames(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")])
        if files:
            for f in files:
                if f not in self.banners_list:
                    self.banners_list.append(f)
            self.banner_count_lbl.config(text=f"Выбрано баннеров: {len(self.banners_list)} шт.")
            self._update_preview()

    def clear_banners(self):
        self.banners_list.clear()
        self.banner_count_lbl.config(text="Не выбраны (можно добавить 1 или несколько PNG)")
        self._update_preview()

    def _banner_overlay_expr(self):
        pos = self.banner_pos.get()
        if pos == "Верх":
            return "(W-w)/2:110"
        if pos == "Низ":
            return "(W-w)/2:H-h-170"
        if pos == "Верхний угол":
            return "45:110"
        if pos == "Нижний угол":
            return "45:H-h-170"
        return "(W-w)/2:(H-h)/2"

    def _preset_args(self):
        mode = self.render_preset.get()
        if mode.startswith("Быстро"):
            return ["-preset", "ultrafast", "-crf", "25"]
        if mode.startswith("Чётко"):
            return ["-preset", "medium", "-crf", "19"]
        return ["-preset", "veryfast", "-crf", "22"]

    def start_processing(self):
        if self.is_running:
            return
        if not self.video_path.get() or not os.path.exists(self.video_path.get()):
            messagebox.showerror("Ошибка", "Выбери исходное видео!")
            return
        if not self.bg_folder.get() or not os.path.isdir(self.bg_folder.get()):
            messagebox.showerror("Ошибка", "Выбери папку с нижними фоновыми видео!")
            return

        bg_videos = (
            glob.glob(os.path.join(self.bg_folder.get(), "*.mp4"))
            + glob.glob(os.path.join(self.bg_folder.get(), "*.mov"))
            + glob.glob(os.path.join(self.bg_folder.get(), "*.mkv"))
        )
        if not bg_videos:
            messagebox.showerror("Ошибка", "В папке фонов нет видеофайлов (.mp4 / .mov / .mkv)!")
            return

        self.is_running = True
        self.progress_val = 0.0
        self.status_text.set("РЕНДЕР В ПРОЦЕССЕ")
        self.status_badge.config(bg="#2E1065", fg="#C4B5FD")
        self.start_btn.config(state="disabled", text="⏳ ИДЁТ СБОРКА...")
        threading.Thread(target=self.run_pipeline, args=(bg_videos,), daemon=True).start()

    def run_pipeline(self, bg_videos):
        try:
            ffmpeg_bin, ffprobe_bin = get_ffmpeg_paths()
            if not ffmpeg_bin or not ffprobe_bin:
                self.log("[ОШИБКА] Не найден ffmpeg.exe или ffprobe.exe!")
                return

            os.makedirs(self.out_folder.get(), exist_ok=True)
            src = self.video_path.get()
            clip_len = max(5, int(self.clip_len.get()))
            top_n = max(1, int(self.clip_count.get()))

            if self.moment_mode.get().startswith("По громкости"):
                self.log("Анализирую громкость и динамику звука...")
                moments = find_moments_by_energy(src, ffmpeg_bin, ffprobe_bin, clip_len=clip_len, top_n=top_n)
            else:
                self.log("Распределяю отрезки равномерно по длине видео...")
                moments = find_moments_evenly(src, ffprobe_bin, clip_len=clip_len, top_n=top_n)

            self.log(f"Отрезки (сек): {[int(m) for m in moments]}")
            total = len(moments)

            for idx, start_sec in enumerate(moments, 1):
                bg = random.choice(bg_videos)
                bg_dur = get_duration(bg, ffprobe_bin)
                bg_start = random.uniform(0, max(0.0, bg_dur - clip_len - 1)) if bg_dur > clip_len + 1 else 0.0

                banner_file = None
                if self.banners_list:
                    if self.banner_cycle.get() == "По очереди":
                        banner_file = self.banners_list[(idx - 1) % len(self.banners_list)]
                    else:
                        banner_file = random.choice(self.banners_list)

                out_file = os.path.join(self.out_folder.get(), f"clipforge_{idx:02d}.mp4")
                self.log(f"[{idx}/{total}] Рендерю {os.path.basename(out_file)} -> фон: {os.path.basename(bg)}")

                filter_complex = (
                    "[0:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960[top];"
                    "[1:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960[bot];"
                    "[top][bot]vstack=inputs=2[base]"
                )

                cmd = [
                    ffmpeg_bin, "-y",
                    "-ss", str(start_sec), "-t", str(clip_len), "-i", src,
                    "-ss", str(bg_start), "-t", str(clip_len), "-i", bg
                ]

                if banner_file and os.path.exists(banner_file):
                    bnr_w = int(1080 * max(0.25, min(0.95, self.banner_scale_pct.get() / 100.0)))
                    alpha = max(0.2, min(1.0, float(self.banner_alpha.get())))
                    cmd.extend(["-i", banner_file])
                    overlay_xy = self._banner_overlay_expr()
                    filter_complex += (
                        f";[2:v]scale={bnr_w}:-1,format=rgba,colorchannelmixer=aa={alpha:.2f}[bnr];"
                        f"[base][bnr]overlay={overlay_xy}[outv]"
                    )
                    map_v = "[outv]"
                else:
                    map_v = "[base]"

                cmd.extend([
                    "-filter_complex", filter_complex,
                    "-map", map_v,
                    "-map", "0:a?",
                    "-c:v", "libx264", *self._preset_args(),
                    "-c:a", "aac", "-b:a", "128k",
                    "-shortest",
                    out_file
                ])

                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.progress_val = idx / total

            self.status_text.set("ГОТОВО")
            self.status_badge.config(bg="#064E3B", fg="#34D399")
            self.log(f"ГОТОВО! Файлы сохранены в: {self.out_folder.get()}")
            messagebox.showinfo("Готово", f"Все клипы собраны!\nПапка:\n{self.out_folder.get()}")
        except Exception as e:
            self.status_text.set("ОШИБКА")
            self.status_badge.config(bg="#4C0519", fg="#FDA4AF")
            self.log(f"[ОШИБКА] {e}")
        finally:
            self.is_running = False
            self.start_btn.config(state="normal", text="▶  ЗАПУСТИТЬ СБОРКУ 9:16")


if __name__ == "__main__":
    root = tk.Tk()
    app = NeonStudioApp(root)
    root.mainloop()
