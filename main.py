import os
import sys
import json
import glob
import re
import time
import shutil
import random
import tempfile
import threading
import subprocess
from urllib.request import urlopen, Request
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def run_hidden(cmd, timeout=None, text=False):
    return subprocess.run(
        cmd,
        capture_output=True,
        text=text,
        timeout=timeout,
        creationflags=NO_WINDOW,
    )


def get_ffmpeg_paths():
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    ff_cands = [
        os.path.join(base_dir, "ffmpeg.exe"),
        os.path.join(base_dir, "_internal", "ffmpeg.exe"),
        shutil.which("ffmpeg"),
    ]
    fp_cands = [
        os.path.join(base_dir, "ffprobe.exe"),
        os.path.join(base_dir, "_internal", "ffprobe.exe"),
        shutil.which("ffprobe"),
    ]
    ff = next((p for p in ff_cands if p and os.path.exists(p)), None)
    fp = next((p for p in fp_cands if p and os.path.exists(p)), None)
    return ff, fp


def extract_youtube_id(url: str):
    if not url:
        return None
    patterns = [
        r"youtu\.be/([A-Za-z0-9_-]{6,})",
        r"v=([A-Za-z0-9_-]{6,})",
        r"shorts/([A-Za-z0-9_-]{6,})",
    ]
    for pat in patterns:
        m = re.search(pat, url)
        if m:
            return m.group(1)
    return None


def download_yt_thumb(video_id: str, out_path: str) -> bool:
    urls = [
        f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg",
        f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
    ]
    for u in urls:
        try:
            req = Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(req, timeout=8) as resp:
                data = resp.read()
                if len(data) > 2000:
                    with open(out_path, "wb") as f:
                        f.write(data)
                    return True
        except Exception:
            continue
    return False


def capture_video_frame(src_path: str, out_path: str, ff_bin: str, seek_sec: float = 3.0) -> bool:
    if not src_path or not ff_bin or not os.path.exists(src_path):
        return False
    cmd = [
        ff_bin, "-y",
        "-ss", str(max(0.0, seek_sec)),
        "-i", src_path,
        "-frames:v", "1",
        "-q:v", "3",
        out_path,
    ]
    run_hidden(cmd, timeout=20)
    return os.path.exists(out_path) and os.path.getsize(out_path) > 500


def get_duration(video_path: str, ffprobe_bin: str) -> float:
    if not video_path or not ffprobe_bin or not os.path.exists(video_path):
        return 0.0
    cmd = [
        ffprobe_bin, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path,
    ]
    res = run_hidden(cmd, timeout=20, text=True)
    try:
        return max(0.0, float((res.stdout or "").strip()))
    except Exception:
        return 0.0


def find_font_file(font_name: str):
    fonts_dir = r"C:\Windows\Fonts"
    files = {
        "Arial": "arial.ttf",
        "Arial Black": "ariblk.ttf",
        "Impact": "impact.ttf",
        "Segoe UI": "segoeui.ttf",
        "Tahoma": "tahoma.ttf",
        "Verdana": "verdana.ttf",
        "Trebuchet MS": "trebuc.ttf",
        "Georgia": "georgia.ttf",
        "Times New Roman": "times.ttf",
        "Comic Sans MS": "comic.ttf",
        "Consolas": "consola.ttf",
        "Courier New": "cour.ttf",
    }
    if os.path.isdir(fonts_dir):
        target = files.get(font_name, "arial.ttf")
        p = os.path.join(fonts_dir, target)
        if os.path.exists(p):
            return p.replace("\\", "/").replace(":", "\\:")
        fallback = os.path.join(fonts_dir, "arial.ttf")
        if os.path.exists(fallback):
            return fallback.replace("\\", "/").replace(":", "\\:")
    return None


def escape_drawtext(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


class CleanShortsApp:
    BG_PRESETS = {
        "Тёмный графит": "#0d1017",
        "Глубокий синий": "#0b162c",
        "Тёмный фиолет": "#180e29",
        "Изумрудная ночь": "#091f1a",
        "Тёплый уголь": "#1c1410",
    }

    FONTS = [
        "Arial",
        "Arial Black",
        "Impact",
        "Segoe UI",
        "Tahoma",
        "Verdana",
        "Trebuchet MS",
        "Georgia",
        "Times New Roman",
        "Comic Sans MS",
        "Consolas",
        "Courier New",
    ]

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Vertical Cut // Minimal")
        self.root.geometry("1080x680")
        self.root.minsize(960, 620)
        self.root.configure(bg="#0c0f16")

        self.temp_dir = tempfile.mkdtemp(prefix="vcut_clean_")
        self.ff, self.fp = get_ffmpeg_paths()
        self.top_photo = None
        self.running = False

        self._build_ui()
        self._redraw_preview()

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0c0f16")
        style.configure("Card.TFrame", background="#141925")
        style.configure("TLabel", background="#141925", foreground="#e6edf7", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#141925", foreground="#8b96ab", font=("Segoe UI", 9))
        style.configure("TButton", background="#1e2638", foreground="#f3f6fc", borderwidth=0, padding=7, font=("Segoe UI", 9, "bold"))
        style.map("TButton", background=[("active", "#2a354d")])
        style.configure("Go.TButton", background="#3b6ef6", foreground="#ffffff", borderwidth=0, padding=10, font=("Segoe UI", 10, "bold"))
        style.map("Go.TButton", background=[("active", "#4d7cf8")])

        main = ttk.Frame(self.root, padding=14)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(0, weight=1)

        # Левая колонка: минималистичные настройки
        left = ttk.Frame(main)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        src_card = ttk.Frame(left, style="Card.TFrame", padding=12)
        src_card.pack(fill="x", pady=(0, 10))
        src_card.columnconfigure(1, weight=1)

        ttk.Label(src_card, text="Источник", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        self.video_var = tk.StringVar()
        ttk.Label(src_card, text="Видео / ссылка").grid(row=1, column=0, sticky="w", padx=(0, 8))
        e_vid = ttk.Entry(src_card, textvariable=self.video_var)
        e_vid.grid(row=1, column=1, sticky="ew", padx=(0, 6))
        e_vid.bind("<FocusOut>", lambda _e: self.refresh_source_preview())
        ttk.Button(src_card, text="Файл", command=self.pick_video).grid(row=1, column=2)

        self.bg_folder_var = tk.StringVar()
        ttk.Label(src_card, text="Папка фонов").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=(6, 0))
        ttk.Entry(src_card, textvariable=self.bg_folder_var).grid(row=2, column=1, sticky="ew", padx=(0, 6), pady=(6, 0))
        ttk.Button(src_card, text="Папка", command=self.pick_bg_folder).grid(row=2, column=2, pady=(6, 0))

        self.out_folder_var = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Desktop", "Vertical_Clips"))
        ttk.Label(src_card, text="Куда сохранять").grid(row=3, column=0, sticky="w", padx=(0, 8), pady=(6, 0))
        ttk.Entry(src_card, textvariable=self.out_folder_var).grid(row=3, column=1, sticky="ew", padx=(0, 6), pady=(6, 0))
        ttk.Button(src_card, text="Куда", command=self.pick_out_folder).grid(row=3, column=2, pady=(6, 0))

        # Карточка параметров и текста/шрифтов
        opt_card = ttk.Frame(left, style="Card.TFrame", padding=12)
        opt_card.pack(fill="x", pady=(0, 10))
        opt_card.columnconfigure(1, weight=1)
        opt_card.columnconfigure(3, weight=1)

        ttk.Label(opt_card, text="Нарезка, фон и текст", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

        self.bg_preset_var = tk.StringVar(value="Тёмный графит")
        ttk.Label(opt_card, text="Фон снизу").grid(row=1, column=0, sticky="w")
        cb_bg = ttk.Combobox(opt_card, textvariable=self.bg_preset_var, values=list(self.BG_PRESETS.keys()), state="readonly")
        cb_bg.grid(row=1, column=1, sticky="ew", padx=(4, 12))
        cb_bg.bind("<<ComboboxSelected>>", lambda _e: self._redraw_preview())

        self.share_var = tk.StringVar(value="50%")
        ttk.Label(opt_card, text="Доля низа").grid(row=1, column=2, sticky="w")
        cb_sh = ttk.Combobox(opt_card, textvariable=self.share_var, values=["40%", "50%", "60%"], state="readonly")
        cb_sh.grid(row=1, column=3, sticky="ew", padx=(4, 0))
        cb_sh.bind("<<ComboboxSelected>>", lambda _e: self._redraw_preview())

        self.clip_len_var = tk.StringVar(value="30")
        ttk.Label(opt_card, text="Длина (сек)").grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(opt_card, textvariable=self.clip_len_var, width=8).grid(row=2, column=1, sticky="w", padx=(4, 12), pady=(8, 0))

        self.clip_cnt_var = tk.StringVar(value="5")
        ttk.Label(opt_card, text="Кол-во").grid(row=2, column=2, sticky="w", pady=(8, 0))
        ttk.Entry(opt_card, textvariable=self.clip_cnt_var, width=8).grid(row=2, column=3, sticky="w", padx=(4, 0), pady=(8, 0))

        self.text_var = tk.StringVar(value="")
        ttk.Label(opt_card, text="Текст в кадр").grid(row=3, column=0, sticky="w", pady=(8, 0))
        e_txt = ttk.Entry(opt_card, textvariable=self.text_var)
        e_txt.grid(row=3, column=1, sticky="ew", padx=(4, 12), pady=(8, 0))
        e_txt.bind("<KeyRelease>", lambda _e: self._redraw_preview())

        self.font_var = tk.StringVar(value="Arial")
        ttk.Label(opt_card, text="Шрифт").grid(row=3, column=2, sticky="w", pady=(8, 0))
        cb_fn = ttk.Combobox(opt_card, textvariable=self.font_var, values=self.FONTS, state="readonly")
        cb_fn.grid(row=3, column=3, sticky="ew", padx=(4, 0), pady=(8, 0))
        cb_fn.bind("<<ComboboxSelected>>", lambda _e: self._redraw_preview())

        self.mute_bg_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(opt_card, text="Без звука фона", variable=self.mute_bg_var).grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))

        ttk.Button(left, text="Нарезать ролики", style="Go.TButton", command=self.start_render).pack(fill="x", pady=(0, 10))

        # Лог
        log_card = ttk.Frame(left, style="Card.TFrame", padding=10)
        log_card.pack(fill="both", expand=True)
        ttk.Label(log_card, text="Статус", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.log_txt = tk.Text(log_card, height=6, bg="#0d111a", fg="#c8d2e3", relief="flat", font=("Consolas", 9))
        self.log_txt.pack(fill="both", expand=True, pady=(4, 0))

        # Правая колонка: чистое превью 9:16
        right = ttk.Frame(main, style="Card.TFrame", padding=14)
        right.grid(row=0, column=1, sticky="nsew")

        ttk.Label(right, text="Превью 9:16", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))
        self.canvas = tk.Canvas(right, width=250, height=444, bg="#07090e", highlightthickness=1, highlightbackground="#263047")
        self.canvas.pack(anchor="center")

        self.info_lbl = ttk.Label(right, text="Готово", style="Muted.TLabel")
        self.info_lbl.pack(anchor="center", pady=(8, 0))

    def log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.log_txt.insert("end", f"[{ts}] {msg}\n")
        self.log_txt.see("end")

    def pick_video(self):
        p = filedialog.askopenfilename(
            parent=self.root,
            filetypes=[("Video files", "*.mp4 *.mov *.mkv *.avi *.webm"), ("All files", "*.*")]
        )
        if p:
            self.video_var.set(p)
            self.refresh_source_preview()

    def pick_bg_folder(self):
        d = filedialog.askdirectory(parent=self.root)
        if d:
            self.bg_folder_var.set(d)
            self.log(f"Папка фонов: {d}")

    def pick_out_folder(self):
        d = filedialog.askdirectory(parent=self.root)
        if d:
            self.out_folder_var.set(d)

    def refresh_source_preview(self):
        src = self.video_var.get().strip()
        if not src:
            self.top_photo = None
            self._redraw_preview()
            return

        def task():
            thumb_file = os.path.join(self.temp_dir, "top_frame.jpg")
            ok = False
            if os.path.exists(src) and self.ff:
                ok = capture_video_frame(src, thumb_file, self.ff, 3.0) or capture_video_frame(src, thumb_file, self.ff, 0.0)
            elif src.startswith("http://") or src.startswith("https://"):
                vid_id = extract_youtube_id(src)
                if vid_id:
                    ok = download_yt_thumb(vid_id, thumb_file)

            if ok and HAS_PIL and os.path.exists(thumb_file):
                img = Image.open(thumb_file).convert("RGB")
                self.root.after(0, lambda im=img: self._set_top_image(im))
                self.root.after(0, lambda: self.log("Кадр для превью загружен."))
            else:
                self.root.after(0, lambda: self.log("Не удалось получить кадр по ссылке — проверь ссылку или выбери файл."))

        threading.Thread(target=task, daemon=True).start()

    def _set_top_image(self, pil_img):
        self._raw_top_pil = pil_img
        self._redraw_preview()

    def _redraw_preview(self):
        w, h = 250, 444
        self.canvas.delete("all")

        share_map = {"40%": 0.4, "50%": 0.5, "60%": 0.6}
        bot_ratio = share_map.get(self.share_var.get(), 0.5)
        bot_h = int(h * bot_ratio)
        top_h = h - bot_h

        # Верхняя часть
        if HAS_PIL and getattr(self, "_raw_top_pil", None) is not None:
            im = self._raw_top_pil.copy()
            im = im.resize((w, top_h))
            self.top_photo = ImageTk.PhotoImage(im)
            self.canvas.create_image(0, 0, anchor="nw", image=self.top_photo)
        else:
            self.canvas.create_rectangle(0, 0, w, top_h, fill="#111622", outline="")
            self.canvas.create_text(w // 2, top_h // 2, text="ВИДЕО СВЕРХУ", fill="#7d889e", font=("Segoe UI", 10, "bold"))

        # Нижняя часть
        bot_color = self.BG_PRESETS.get(self.bg_preset_var.get(), "#0d1017")
        self.canvas.create_rectangle(0, top_h, w, h, fill=bot_color, outline="")
        self.canvas.create_text(
            w // 2, top_h + bot_h // 2,
            text=self.bg_preset_var.get(),
            fill="#9aa6bd", font=("Segoe UI", 9)
        )

        # Линия раздела
        self.canvas.create_line(0, top_h, w, top_h, fill="#2d3954", width=1)

        # Текст пользователя с выбранным шрифтом
        txt = self.text_var.get().strip()
        if txt:
            fn = self.font_var.get() or "Arial"
            self.canvas.create_text(
                w // 2, top_h,
                text=txt,
                fill="#ffffff",
                font=(fn, 13, "bold"),
                width=w - 20,
            )

        self.info_lbl.configure(text=f"Низ: {self.share_var.get()} • Шрифт: {self.font_var.get()}")

    def start_render(self):
        if self.running:
            self.log("Рендер уже выполняется.")
            return

        src = self.video_var.get().strip()
        if not src or not os.path.exists(src):
            messagebox.showwarning("Файл не выбран", "Для локальной нарезки выбери видеофайл кнопкой «Файл».")
            return
        if not self.ff or not self.fp:
            messagebox.showerror("FFmpeg не найден", "Не найдены ffmpeg.exe / ffprobe.exe рядом с программой.")
            return

        self.running = True
        threading.Thread(target=self._render_worker, args=(src,), daemon=True).start()

    def _render_worker(self, src_path: str):
        try:
            out_dir = self.out_folder_var.get().strip() or os.path.join(os.path.expanduser("~"), "Desktop", "Vertical_Clips")
            os.makedirs(out_dir, exist_ok=True)

            clip_len = max(5, int(self.clip_len_var.get() or "30"))
            clip_cnt = max(1, int(self.clip_cnt_var.get() or "5"))
            dur = get_duration(src_path, self.fp)
            if dur <= 0:
                self.root.after(0, lambda: self.log("Не удалось прочитать длительность видео."))
                return

            if dur <= clip_len or clip_cnt == 1:
                starts = [0.0]
            else:
                max_st = max(0.0, dur - clip_len)
                starts = [round(i * (max_st / (clip_cnt - 1)), 2) for i in range(clip_cnt)]

            bg_files = []
            bg_dir = self.bg_folder_var.get().strip()
            if bg_dir and os.path.isdir(bg_dir):
                for ext in ("*.mp4", "*.mov", "*.mkv", "*.webm"):
                    bg_files.extend(glob.glob(os.path.join(bg_dir, ext)))

            share_map = {"40%": 0.4, "50%": 0.5, "60%": 0.6}
            bot_ratio = share_map.get(self.share_var.get(), 0.5)
            out_w, out_h = 1080, 1920
            bot_h = int(out_h * bot_ratio)
            bot_h -= bot_h % 2
            top_h = out_h - bot_h

            font_path = find_font_file(self.font_var.get())
            overlay_txt = escape_drawtext(self.text_var.get().strip())

            for idx, st in enumerate(starts, 1):
                out_file = os.path.join(out_dir, f"clip_{idx:02d}.mp4")
                self.root.after(0, lambda i=idx, n=len(starts): self.log(f"Рендер {i}/{n}..."))

                cmd = [self.ff, "-y", "-ss", str(st), "-t", str(clip_len), "-i", src_path]
                has_bg_video = bool(bg_files)
                if has_bg_video:
                    bg_pick = random.choice(bg_files)
                    cmd.extend(["-stream_loop", "-1", "-i", bg_pick])
                    fc = (
                        f"[0:v]scale={out_w}:{top_h}:force_original_aspect_ratio=increase,crop={out_w}:{top_h}[top];"
                        f"[1:v]scale={out_w}:{bot_h}:force_original_aspect_ratio=increase,crop={out_w}:{bot_h}[bot];"
                        f"[top][bot]vstack=inputs=2[v0]"
                    )
                else:
                    hex_bg = self.BG_PRESETS.get(self.bg_preset_var.get(), "#0d1017").lstrip("#")
                    cmd.extend(["-f", "lavfi", "-i", f"color=c=0x{hex_bg}:s={out_w}x{bot_h}:r=30:d={clip_len}"])
                    fc = (
                        f"[0:v]scale={out_w}:{top_h}:force_original_aspect_ratio=increase,crop={out_w}:{top_h}[top];"
                        f"[top][1:v]vstack=inputs=2[v0]"
                    )

                cur = "[v0]"
                if overlay_txt and font_path:
                    fc += (
                        f";{cur}drawtext=fontfile='{font_path}':text='{overlay_txt}':"
                        f"fontcolor=white:fontsize=46:x=(w-text_w)/2:y={top_h - 24}[v1]"
                    )
                    cur = "[v1]"

                cmd.extend([
                    "-filter_complex", fc,
                    "-map", cur,
                    "-map", "0:a?",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k",
                    "-shortest",
                    out_file,
                ])

                res = run_hidden(cmd, text=True)
                if res.returncode == 0 and os.path.exists(out_file) and os.path.getsize(out_file) > 1024:
                    self.root.after(0, lambda f=os.path.basename(out_file): self.log(f"Готово: {f}"))
                else:
                    err = ((res.stderr or "").strip().splitlines() or ["Ошибка ffmpeg"])[-1]
                    self.root.after(0, lambda e=err: self.log(f"Ошибка: {e}"))

            self.root.after(0, lambda d=out_dir: self.log(f"Завершено. Папка: {d}"))
            try:
                os.startfile(out_dir)
            except Exception:
                pass
        finally:
            self.running = False


def main():
    root = tk.Tk()
    CleanShortsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
