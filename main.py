import os
import sys
import re
import glob
import json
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


def run_cmd(cmd, timeout=None, text=False):
    return subprocess.run(
        cmd,
        capture_output=True,
        text=text,
        timeout=timeout,
        creationflags=NO_WINDOW,
    )


def get_ffmpeg_tools():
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


def extract_yt_id(url: str):
    if not url:
        return None
    for pat in [
        r"youtu\.be/([A-Za-z0-9_-]{6,})",
        r"[?&]v=([A-Za-z0-9_-]{6,})",
        r"shorts/([A-Za-z0-9_-]{6,})",
        r"embed/([A-Za-z0-9_-]{6,})",
    ]:
        m = re.search(pat, url)
        if m:
            return m.group(1)
    return None


def download_yt_thumb(video_id: str, out_jpg: str) -> bool:
    for size in ("maxresdefault.jpg", "sddefault.jpg", "hqdefault.jpg"):
        url = f"https://i.ytimg.com/vi/{video_id}/{size}"
        try:
            req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(req, timeout=8) as resp:
                data = resp.read()
                if len(data) > 2048:
                    with open(out_jpg, "wb") as f:
                        f.write(data)
                    return True
        except Exception:
            continue
    return False


def grab_frame(src_file: str, out_jpg: str, ff_bin: str, seek_sec: float = 2.0) -> bool:
    if not src_file or not ff_bin or not os.path.exists(src_file):
        return False
    cmd = [
        ff_bin, "-y",
        "-ss", str(max(0.0, seek_sec)),
        "-i", src_file,
        "-frames:v", "1",
        "-q:v", "3",
        out_jpg,
    ]
    run_cmd(cmd, timeout=20)
    return os.path.exists(out_jpg) and os.path.getsize(out_jpg) > 512


def probe_duration(video_file: str, fp_bin: str) -> float:
    if not video_file or not fp_bin or not os.path.exists(video_file):
        return 0.0
    cmd = [
        fp_bin, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_file,
    ]
    res = run_cmd(cmd, timeout=20, text=True)
    try:
        return max(0.0, float((res.stdout or "").strip()))
    except Exception:
        return 0.0


def find_font_file(font_name: str):
    fonts_dir = r"C:\Windows\Fonts"
    font_map = {
        "Comic Sans MS": "comic.ttf",
        "Impact": "impact.ttf",
        "Arial Black": "ariblk.ttf",
        "Arial": "arial.ttf",
        "Segoe UI": "segoeui.ttf",
        "Trebuchet MS": "trebuc.ttf",
        "Verdana": "verdana.ttf",
        "Tahoma": "tahoma.ttf",
        "Georgia": "georgia.ttf",
        "Times New Roman": "times.ttf",
        "Consolas": "consola.ttf",
        "Courier New": "cour.ttf",
    }
    if os.path.isdir(fonts_dir):
        target = font_map.get(font_name, "comic.ttf")
        full = os.path.join(fonts_dir, target)
        if os.path.exists(full):
            return full.replace("\\", "/").replace(":", "\\:")
        fallback = os.path.join(fonts_dir, "arial.ttf")
        if os.path.exists(fallback):
            return fallback.replace("\\", "/").replace(":", "\\:")
    return None


def escape_ff_text(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


class ToonClipperStudio:
    UI_SKINS = {
        "Мульт-Неон": {
            "bg": "#130f26",
            "card": "#20193d",
            "accent": "#ff4ecd",
            "title": "#facc15",
            "btn": "#352866",
            "btn_act": "#4a388c",
            "text": "#fff9ff",
            "muted": "#bdb2e6",
        },
        "Карамель-Поп": {
            "bg": "#21121d",
            "card": "#331b2c",
            "accent": "#fb7185",
            "title": "#fde047",
            "btn": "#522945",
            "btn_act": "#6e375d",
            "text": "#fff5f7",
            "muted": "#e5b8c5",
        },
        "Кислотный Лайм": {
            "bg": "#0b1e19",
            "card": "#133028",
            "accent": "#22d3ee",
            "title": "#a3e635",
            "btn": "#1d4a3e",
            "btn_act": "#266353",
            "text": "#f0fdf9",
            "muted": "#9fd6c6",
        },
        "Космо-Аркада": {
            "bg": "#0c1326",
            "card": "#15203d",
            "accent": "#38bdf8",
            "title": "#f472b6",
            "btn": "#223463",
            "btn_act": "#2e4685",
            "text": "#f0f7ff",
            "muted": "#a5bee8",
        },
    }

    BG_SCENES = {
        "Шары: Неоновый дождь": ("#120e29", "balls", ["#ff4ecd", "#38bdf8", "#facc15", "#a855f7", "#4ade80"]),
        "Шары: Конфетти": ("#1e0e22", "balls", ["#fb7185", "#fbbf24", "#34d399", "#60a5fa", "#f472b6"]),
        "Шары: Кислотные": ("#0b2117", "balls", ["#a3e635", "#22d3ee", "#facc15", "#4ade80", "#38bdf8"]),
        "Шары: Огненные": ("#24100d", "balls", ["#fb923c", "#ef4444", "#facc15", "#f43f5e", "#fdba74"]),
        "Шары: Космос": ("#0c1228", "balls", ["#818cf8", "#38bdf8", "#c084fc", "#2dd4bf", "#f472b6"]),
        "Сабвей: Городской трек": ("#12192e", "subway", ["#f97316", "#38bdf8", "#facc15", "#ef4444"]),
        "Сабвей: Ночной метрополитен": ("#0d1121", "subway", ["#22d3ee", "#f472b6", "#facc15", "#a855f7"]),
        "Сабвей: Солнечный экспресс": ("#24190c", "subway", ["#facc15", "#fb923c", "#ef4444", "#4ade80"]),
        "Мини-игра: Пинбол": ("#170f2e", "arcade", ["#ff4ecd", "#facc15", "#22d3ee", "#4ade80"]),
        "Мини-игра: Змейка-неон": ("#0d1f1a", "arcade", ["#4ade80", "#facc15", "#38bdf8", "#fb7185"]),
        "Мини-игра: Прыжок по блокам": ("#1b1336", "arcade", ["#c084fc", "#f97316", "#22d3ee", "#fde047"]),
    }

    TEXT_COLORS = {
        "Жёлтый": "#facc15",
        "Белый": "#ffffff",
        "Розовый": "#ff4ecd",
        "Голубой": "#38bdf8",
        "Салатовый": "#a3e635",
        "Оранжевый": "#fb923c",
        "Фиолетовый": "#c084fc",
        "Коралловый": "#fb7185",
    }

    FONTS = [
        "Comic Sans MS",
        "Impact",
        "Arial Black",
        "Trebuchet MS",
        "Arial",
        "Segoe UI",
        "Verdana",
        "Tahoma",
        "Georgia",
        "Times New Roman",
        "Consolas",
        "Courier New",
    ]

    RESOLUTIONS = {
        "1080x1920 (Full HD)": (1080, 1920),
        "720x1280 (HD)": (720, 1280),
        "540x960 (Быстро)": (540, 960),
    }

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ToonCut Studio // 9:16")
        self.root.geometry("1200x770")
        self.root.minsize(1040, 680)

        self.tmp_dir = tempfile.mkdtemp(prefix="tooncut_pro_")
        self.ff, self.fp = get_ffmpeg_tools()
        self.top_pil = None
        self.top_tk = None
        self.running = False
        self.phase = 0.0
        self.bg_files_cache = []

        self._init_vars()
        self._build_ui()
        self._apply_skin()
        self._animate_loop()

    def _init_vars(self):
        self.skin_var = tk.StringVar(value="Мульт-Неон")
        self.layout_var = tk.StringVar(value="Превью справа")
        self.glare_var = tk.BooleanVar(value=True)
        self.mirror_bg_var = tk.BooleanVar(value=False)
        self.mute_bg_var = tk.BooleanVar(value=True)
        self.open_after_var = tk.BooleanVar(value=True)

        self.src_var = tk.StringVar()
        self.bg_dir_var = tk.StringVar()
        self.bg_choice_var = tk.StringVar(value="Случайный из папки / сцена")
        self.banner_var = tk.StringVar()
        self.out_dir_var = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Desktop", "ToonCut_Clips"))

        self.scene_var = tk.StringVar(value="Шары: Неоновый дождь")
        self.share_var = tk.StringVar(value="50%")
        self.len_var = tk.StringVar(value="30")
        self.cnt_var = tk.StringVar(value="5")
        self.txt_var = tk.StringVar(value="")
        self.font_var = tk.StringVar(value="Comic Sans MS")
        self.color_var = tk.StringVar(value="Жёлтый")
        self.pos_var = tk.StringVar(value="На стыке")
        self.res_var = tk.StringVar(value="1080x1920 (Full HD)")

    def _build_ui(self):
        self.main_wrap = ttk.Frame(self.root, padding=14)
        self.main_wrap.pack(fill="both", expand=True)
        self.main_wrap.columnconfigure(0, weight=3)
        self.main_wrap.columnconfigure(1, weight=2)
        self.main_wrap.rowconfigure(0, weight=1)

        self.controls_panel = ttk.Frame(self.main_wrap)
        self.preview_panel = ttk.Frame(self.main_wrap, style="Card.TFrame", padding=14)

        self._place_panels()

        # Карточка 1: Дизайн, раскладка и пресеты
        c_ui = ttk.Frame(self.controls_panel, style="Card.TFrame", padding=12)
        c_ui.pack(fill="x", pady=(0, 8))
        for c in (1, 3):
            c_ui.columnconfigure(c, weight=1)
        ttk.Label(c_ui, text="1. Дизайн, кнопки и пресеты", style="Head.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))

        ttk.Label(c_ui, text="Тема окна").grid(row=1, column=0, sticky="w")
        cb_sk = ttk.Combobox(c_ui, textvariable=self.skin_var, values=list(self.UI_SKINS.keys()), state="readonly")
        cb_sk.grid(row=1, column=1, sticky="ew", padx=(4, 10))
        cb_sk.bind("<<ComboboxSelected>>", lambda _e: self._apply_skin())

        ttk.Label(c_ui, text="Расположение").grid(row=1, column=2, sticky="w")
        cb_ly = ttk.Combobox(c_ui, textvariable=self.layout_var, values=["Превью справа", "Превью слева"], state="readonly")
        cb_ly.grid(row=1, column=3, sticky="ew", padx=(4, 0))
        cb_ly.bind("<<ComboboxSelected>>", lambda _e: self._place_panels())

        ttk.Checkbutton(c_ui, text="Блики в превью", variable=self.glare_var).grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))

        btn_bar = ttk.Frame(c_ui, style="Card.TFrame")
        btn_bar.grid(row=2, column=2, columnspan=2, sticky="e", pady=(6, 0))
        ttk.Button(btn_bar, text="Сохранить пресет", command=self.save_preset).pack(side="left", padx=(0, 6))
        ttk.Button(btn_bar, text="Загрузить", command=self.load_preset).pack(side="left")

        # Карточка 2: Источник, папка фонов (на 30+ файлов) и баннер
        c_src = ttk.Frame(self.controls_panel, style="Card.TFrame", padding=12)
        c_src.pack(fill="x", pady=(0, 8))
        c_src.columnconfigure(1, weight=1)
        ttk.Label(c_src, text="2. Источник, фоны и пути", style="Head.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        ttk.Label(c_src, text="Видео / ссылка").grid(row=1, column=0, sticky="w", padx=(0, 8))
        e_src = ttk.Entry(c_src, textvariable=self.src_var)
        e_src.grid(row=1, column=1, sticky="ew", padx=(0, 6))
        e_src.bind("<FocusOut>", lambda _e: self.refresh_source_preview())
        e_src.bind("<Return>", lambda _e: self.refresh_source_preview())
        ttk.Button(c_src, text="Файл", command=self.pick_video).grid(row=1, column=2)

        ttk.Label(c_src, text="Папка фонов").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=(6, 0))
        ttk.Entry(c_src, textvariable=self.bg_dir_var).grid(row=2, column=1, sticky="ew", padx=(0, 6), pady=(6, 0))
        ttk.Button(c_src, text="Папка", command=self.pick_bg_dir).grid(row=2, column=2, pady=(6, 0))

        ttk.Label(c_src, text="Ролик из папки").grid(row=3, column=0, sticky="w", padx=(0, 8), pady=(6, 0))
        self.cb_bg_file = ttk.Combobox(c_src, textvariable=self.bg_choice_var, values=["Случайный из папки / сцена"], state="readonly")
        self.cb_bg_file.grid(row=3, column=1, columnspan=2, sticky="ew", pady=(6, 0))

        ttk.Label(c_src, text="Баннер").grid(row=4, column=0, sticky="w", padx=(0, 8), pady=(6, 0))
        ttk.Entry(c_src, textvariable=self.banner_var).grid(row=4, column=1, sticky="ew", padx=(0, 6), pady=(6, 0))
        ttk.Button(c_src, text="Баннер", command=self.pick_banner).grid(row=4, column=2, pady=(6, 0))

        ttk.Label(c_src, text="Куда сохранить").grid(row=5, column=0, sticky="w", padx=(0, 8), pady=(6, 0))
        ttk.Entry(c_src, textvariable=self.out_dir_var).grid(row=5, column=1, sticky="ew", padx=(0, 6), pady=(6, 0))
        ttk.Button(c_src, text="Куда", command=self.pick_out_dir).grid(row=5, column=2, pady=(6, 0))

        # Карточка 3: Сцены (шары / сабвей / мини-игры), текст, шрифты и цвета
        c_cfg = ttk.Frame(self.controls_panel, style="Card.TFrame", padding=12)
        c_cfg.pack(fill="x", pady=(0, 8))
        for col in (1, 3):
            c_cfg.columnconfigure(col, weight=1)
        ttk.Label(c_cfg, text="3. Сцены, текст, шрифты и цвета", style="Head.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))

        ttk.Label(c_cfg, text="Сцена низа").grid(row=1, column=0, sticky="w")
        ttk.Combobox(c_cfg, textvariable=self.scene_var, values=list(self.BG_SCENES.keys()), state="readonly").grid(row=1, column=1, sticky="ew", padx=(4, 10))

        ttk.Label(c_cfg, text="Доля низа").grid(row=1, column=2, sticky="w")
        ttk.Combobox(c_cfg, textvariable=self.share_var, values=["35%", "50%", "60%", "70%"], state="readonly").grid(row=1, column=3, sticky="ew", padx=(4, 0))

        ttk.Label(c_cfg, text="Длина (сек)").grid(row=2, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(c_cfg, textvariable=self.len_var, width=8).grid(row=2, column=1, sticky="w", padx=(4, 10), pady=(6, 0))

        ttk.Label(c_cfg, text="Кол-во").grid(row=2, column=2, sticky="w", pady=(6, 0))
        ttk.Entry(c_cfg, textvariable=self.cnt_var, width=8).grid(row=2, column=3, sticky="w", padx=(4, 0), pady=(6, 0))

        ttk.Label(c_cfg, text="Текст").grid(row=3, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(c_cfg, textvariable=self.txt_var).grid(row=3, column=1, sticky="ew", padx=(4, 10), pady=(6, 0))

        ttk.Label(c_cfg, text="Шрифт").grid(row=3, column=2, sticky="w", pady=(6, 0))
        ttk.Combobox(c_cfg, textvariable=self.font_var, values=self.FONTS, state="readonly").grid(row=3, column=3, sticky="ew", padx=(4, 0), pady=(6, 0))

        ttk.Label(c_cfg, text="Цвет текста").grid(row=4, column=0, sticky="w", pady=(6, 0))
        ttk.Combobox(c_cfg, textvariable=self.color_var, values=list(self.TEXT_COLORS.keys()), state="readonly").grid(row=4, column=1, sticky="ew", padx=(4, 10), pady=(6, 0))

        ttk.Label(c_cfg, text="Качество").grid(row=4, column=2, sticky="w", pady=(6, 0))
        ttk.Combobox(c_cfg, textvariable=self.res_var, values=list(self.RESOLUTIONS.keys()), state="readonly").grid(row=4, column=3, sticky="ew", padx=(4, 0), pady=(6, 0))

        ttk.Label(c_cfg, text="Позиция").grid(row=5, column=0, sticky="w", pady=(6, 0))
        ttk.Combobox(c_cfg, textvariable=self.pos_var, values=["На стыке", "Сверху", "Снизу"], state="readonly").grid(row=5, column=1, sticky="ew", padx=(4, 10), pady=(6, 0))

        ttk.Checkbutton(c_cfg, text="Зеркалить фон", variable=self.mirror_bg_var).grid(row=5, column=2, sticky="w", pady=(6, 0))
        ttk.Checkbutton(c_cfg, text="Без звука фона", variable=self.mute_bg_var).grid(row=5, column=3, sticky="w", pady=(6, 0))

        ttk.Checkbutton(c_cfg, text="Открыть папку после сборки", variable=self.open_after_var).grid(row=6, column=0, columnspan=4, sticky="w", pady=(6, 0))

        ttk.Button(self.controls_panel, text="Нарезать ролики", style="Cut.TButton", command=self.start_render).pack(fill="x", pady=(0, 8))

        # Лог
        c_log = ttk.Frame(self.controls_panel, style="Card.TFrame", padding=10)
        c_log.pack(fill="both", expand=True)
        ttk.Label(c_log, text="Лог", style="Head.TLabel").pack(anchor="w")
        self.log_widget = tk.Text(c_log, height=5, bg="#0e0b1c", fg="#f8f5ff", relief="flat", font=("Consolas", 9))
        self.log_widget.pack(fill="both", expand=True, pady=(4, 0))

        # Панель превью
        ttk.Label(self.preview_panel, text="Превью 9:16", style="Head.TLabel").pack(anchor="w", pady=(0, 8))
        self.canvas = tk.Canvas(self.preview_panel, width=264, height=470, bg="#090712", highlightthickness=2, highlightbackground="#ff4ecd")
        self.canvas.pack(anchor="center")
        self.info_lbl = ttk.Label(self.preview_panel, text="Готово", style="Muted.TLabel")
        self.info_lbl.pack(anchor="center", pady=(8, 0))

    def _place_panels(self):
        if self.layout_var.get() == "Превью слева":
            self.preview_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
            self.controls_panel.grid(row=0, column=1, sticky="nsew")
        else:
            self.controls_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
            self.preview_panel.grid(row=0, column=1, sticky="nsew")

    def _apply_skin(self):
        sk = self.UI_SKINS.get(self.skin_var.get(), self.UI_SKINS["Мульт-Неон"])
        self.root.configure(bg=sk["bg"])
        st = ttk.Style()
        st.theme_use("clam")
        st.configure("TFrame", background=sk["bg"])
        st.configure("Card.TFrame", background=sk["card"])
        st.configure("TLabel", background=sk["card"], foreground=sk["text"], font=("Comic Sans MS", 9))
        st.configure("Muted.TLabel", background=sk["card"], foreground=sk["muted"], font=("Comic Sans MS", 9))
        st.configure("Head.TLabel", background=sk["card"], foreground=sk["title"], font=("Comic Sans MS", 10, "bold"))
        st.configure("TButton", background=sk["btn"], foreground=sk["text"], borderwidth=0, padding=6, font=("Comic Sans MS", 9, "bold"))
        st.map("TButton", background=[("active", sk["btn_act"])])
        st.configure("Cut.TButton", background=sk["accent"], foreground="#ffffff", borderwidth=0, padding=10, font=("Comic Sans MS", 11, "bold"))
        st.map("Cut.TButton", background=[("active", sk["btn_act"])])
        st.configure("TCheckbutton", background=sk["card"], foreground=sk["text"], font=("Comic Sans MS", 9))
        st.map("TCheckbutton", background=[("active", sk["card"])])
        if hasattr(self, "canvas"):
            self.canvas.configure(highlightbackground=sk["accent"])

    def log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.log_widget.insert("end", f"[{ts}] {msg}\n")
        self.log_widget.see("end")

    def save_preset(self):
        path = filedialog.asksaveasfilename(
            parent=self.root,
            defaultextension=".json",
            filetypes=[("JSON preset", "*.json")],
        )
        if not path:
            return
        data = {
            "skin": self.skin_var.get(),
            "layout": self.layout_var.get(),
            "glare": self.glare_var.get(),
            "bg_dir": self.bg_dir_var.get(),
            "banner": self.banner_var.get(),
            "out_dir": self.out_dir_var.get(),
            "scene": self.scene_var.get(),
            "share": self.share_var.get(),
            "len": self.len_var.get(),
            "cnt": self.cnt_var.get(),
            "txt": self.txt_var.get(),
            "font": self.font_var.get(),
            "color": self.color_var.get(),
            "pos": self.pos_var.get(),
            "res": self.res_var.get(),
            "mirror_bg": self.mirror_bg_var.get(),
            "mute_bg": self.mute_bg_var.get(),
            "open_after": self.open_after_var.get(),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        self.log(f"Пресет сохранён: {os.path.basename(path)}")

    def load_preset(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=[("JSON preset", "*.json")])
        if not path or not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        self.skin_var.set(d.get("skin", self.skin_var.get()))
        self.layout_var.set(d.get("layout", self.layout_var.get()))
        self.glare_var.set(bool(d.get("glare", True)))
        self.bg_dir_var.set(d.get("bg_dir", ""))
        self.banner_var.set(d.get("banner", ""))
        self.out_dir_var.set(d.get("out_dir", self.out_dir_var.get()))
        self.scene_var.set(d.get("scene", self.scene_var.get()))
        self.share_var.set(d.get("share", self.share_var.get()))
        self.len_var.set(str(d.get("len", "30")))
        self.cnt_var.set(str(d.get("cnt", "5")))
        self.txt_var.set(d.get("txt", ""))
        self.font_var.set(d.get("font", self.font_var.get()))
        self.color_var.set(d.get("color", self.color_var.get()))
        self.pos_var.set(d.get("pos", self.pos_var.get()))
        self.res_var.set(d.get("res", self.res_var.get()))
        self.mirror_bg_var.set(bool(d.get("mirror_bg", False)))
        self.mute_bg_var.set(bool(d.get("mute_bg", True)))
        self.open_after_var.set(bool(d.get("open_after", True)))
        self._apply_skin()
        self._place_panels()
        self._scan_bg_folder()
        self.log(f"Пресет загружен: {os.path.basename(path)}")

    def pick_video(self):
        p = filedialog.askopenfilename(
            parent=self.root,
            filetypes=[("Video files", "*.mp4 *.mov *.mkv *.avi *.webm"), ("All files", "*.*")],
        )
        if p:
            self.src_var.set(p)
            self.refresh_source_preview()

    def pick_bg_dir(self):
        d = filedialog.askdirectory(parent=self.root)
        if d:
            self.bg_dir_var.set(d)
            self._scan_bg_folder()

    def _scan_bg_folder(self):
        d = self.bg_dir_var.get().strip()
        files = []
        if d and os.path.isdir(d):
            for ext in ("*.mp4", "*.mov", "*.mkv", "*.webm", "*.avi"):
                files.extend(glob.glob(os.path.join(d, ext)))
        files.sort()
        self.bg_files_cache = files
        names = ["Случайный из папки / сцена"] + [os.path.basename(x) for x in files]
        self.cb_bg_file["values"] = names
        self.bg_choice_var.set(names[0])
        self.log(f"Найдено фоновых роликов: {len(files)}")

    def pick_banner(self):
        p = filedialog.askopenfilename(
            parent=self.root,
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp"), ("All files", "*.*")],
        )
        if p:
            self.banner_var.set(p)
            self.log(f"Баннер: {os.path.basename(p)}")

    def pick_out_dir(self):
        d = filedialog.askdirectory(parent=self.root)
        if d:
            self.out_dir_var.set(d)

    def refresh_source_preview(self):
        src = self.src_var.get().strip()
        if not src:
            self.top_pil = None
            return

        def worker():
            out_jpg = os.path.join(self.tmp_dir, "src_frame.jpg")
            ok = False
            if os.path.exists(src) and self.ff:
                ok = grab_frame(src, out_jpg, self.ff, 2.0) or grab_frame(src, out_jpg, self.ff, 0.0)
            elif src.startswith("http://") or src.startswith("https://"):
                yt_id = extract_yt_id(src)
                if yt_id:
                    ok = download_yt_thumb(yt_id, out_jpg)

            if ok and HAS_PIL and os.path.exists(out_jpg):
                im = Image.open(out_jpg).convert("RGB")
                self.root.after(0, lambda img=im: setattr(self, "top_pil", img))
                self.root.after(0, lambda: self.log("Кадр для верхнего окна загружен."))
            else:
                self.root.after(0, lambda: self.log("Не удалось подтянуть кадр по ссылке — проверь ссылку или выбери файл."))

        threading.Thread(target=worker, daemon=True).start()

    def _animate_loop(self):
        self.phase += 0.08
        self._draw_preview()
        self.root.after(50, self._animate_loop)

    def _draw_preview(self):
        w, h = 264, 470
        self.canvas.delete("all")

        share_map = {"35%": 0.35, "50%": 0.50, "60%": 0.60, "70%": 0.70}
        bot_ratio = share_map.get(self.share_var.get(), 0.50)
        bot_h = int(h * bot_ratio)
        top_h = h - bot_h

        # Верхний слой (видео/превью)
        if HAS_PIL and self.top_pil is not None:
            im = self.top_pil.copy().resize((w, top_h))
            self.top_tk = ImageTk.PhotoImage(im)
            self.canvas.create_image(0, 0, anchor="nw", image=self.top_tk)
        else:
            self.canvas.create_rectangle(0, 0, w, top_h, fill="#191330", outline="")
            self.canvas.create_text(w // 2, top_h // 2, text="ВИДЕО СВЕРХУ", fill="#e2d9ff", font=("Comic Sans MS", 11, "bold"))

        # Нижний слой (сцены: шары / сабвей / мини-игры)
        base_col, kind, palette = self.BG_SCENES.get(
            self.scene_var.get(), ("#120e29", "balls", ["#ff4ecd", "#38bdf8", "#facc15"])
        )
        self.canvas.create_rectangle(0, top_h, w, h, fill=base_col, outline="")

        if kind == "subway":
            for lane in (1, 2, 3):
                lx = int(w * lane / 4)
                self.canvas.create_line(lx, top_h, lx, h, fill="#3c4c70", width=2)
            for step in range(4):
                ty = top_h + int(((self.phase * 35 + step * 55) % max(20, bot_h)))
                self.canvas.create_line(0, ty, w, ty, fill="#222d47", width=1)
            lane_idx = int(self.phase * 0.5) % 3 + 1
            rx = int(w * lane_idx / 4)
            jump = abs(((self.phase * 1.4) % 2) - 1) * 18
            ry = h - 42 - int(jump)
            self.canvas.create_oval(rx - 13, ry - 13, rx + 13, ry + 13, fill=palette[0], outline="#ffffff", width=2)
        elif kind == "arcade":
            for idx, col in enumerate(palette):
                bx = int(w * (0.2 + 0.2 * idx))
                by = top_h + 36 + ((idx * 38 + int(self.phase * 24)) % max(30, bot_h - 60))
                self.canvas.create_rectangle(bx - 16, by - 9, bx + 16, by + 9, fill=col, outline="#ffffff", width=2)
        else:
            for idx, col in enumerate(palette):
                bx = int(w * (0.16 + 0.17 * idx) + 16 * (0.5 - abs(((self.phase + idx * 0.4) % 2) - 1)))
                by = top_h + int(bot_h * (0.22 + 0.15 * (idx % 4)))
                r = 12 + (idx % 3) * 4
                self.canvas.create_oval(bx - r, by - r, bx + r, by + r, fill=col, outline="#ffffff", width=2)

        # Опциональные блики поверх превью
        if self.glare_var.get():
            gx = int((self.phase * 28) % (w + 90)) - 45
            self.canvas.create_polygon(
                gx, 0, gx + 28, 0, gx - 24, h, gx - 52, h,
                fill="#ffffff", stipple="gray25", outline=""
            )

        sk = self.UI_SKINS.get(self.skin_var.get(), self.UI_SKINS["Мульт-Неон"])
        self.canvas.create_line(0, top_h, w, top_h, fill=sk["accent"], width=2)

        txt = self.txt_var.get().strip()
        if txt:
            pos = self.pos_var.get()
            ty = 26 if pos == "Сверху" else (h - 28 if pos == "Снизу" else top_h)
            col_hex = self.TEXT_COLORS.get(self.color_var.get(), "#facc15")
            self.canvas.create_text(
                w // 2, ty,
                text=txt,
                fill=col_hex,
                font=(self.font_var.get() or "Comic Sans MS", 13, "bold"),
                width=w - 24,
            )

        self.info_lbl.configure(text=f"{self.scene_var.get()} • {self.font_var.get()}")

    def _pick_bg_video(self):
        if not self.bg_files_cache:
            return None
        choice = self.bg_choice_var.get()
        if choice and choice != "Случайный из папки / сцена":
            for path in self.bg_files_cache:
                if os.path.basename(path) == choice:
                    return path
        return random.choice(self.bg_files_cache)

    def start_render(self):
        if self.running:
            self.log("Нарезка уже выполняется.")
            return
        src = self.src_var.get().strip()
        if not src or not os.path.exists(src):
            messagebox.showwarning("Нужен видеофайл", "Выбери локальный видеофайл кнопкой «Файл» для нарезки.")
            return
        if not self.ff or not self.fp:
            messagebox.showerror("Нет FFmpeg", "Не найдены ffmpeg.exe / ffprobe.exe.")
            return

        self.running = True
        threading.Thread(target=self._render_worker, args=(src,), daemon=True).start()

    def _render_worker(self, src_path: str):
        try:
            out_dir = self.out_dir_var.get().strip() or os.path.join(os.path.expanduser("~"), "Desktop", "ToonCut_Clips")
            os.makedirs(out_dir, exist_ok=True)

            clip_len = max(5, int(self.len_var.get() or "30"))
            clip_cnt = max(1, int(self.cnt_var.get() or "5"))
            dur = probe_duration(src_path, self.fp)
            if dur <= 0:
                self.root.after(0, lambda: self.log("Ошибка: не удалось прочитать длительность видео."))
                return

            if dur <= clip_len or clip_cnt == 1:
                starts = [0.0]
            else:
                span = max(0.0, dur - clip_len)
                starts = [round(i * (span / (clip_cnt - 1)), 2) for i in range(clip_cnt)]

            share_map = {"35%": 0.35, "50%": 0.50, "60%": 0.60, "70%": 0.70}
            bot_ratio = share_map.get(self.share_var.get(), 0.50)
            out_w, out_h = self.RESOLUTIONS.get(self.res_var.get(), (1080, 1920))
            bot_h = int(out_h * bot_ratio)
            bot_h -= bot_h % 2
            top_h = out_h - bot_h

            font_file = find_font_file(self.font_var.get())
            txt_esc = escape_ff_text(self.txt_var.get().strip())
            col_ff = self.TEXT_COLORS.get(self.color_var.get(), "#facc15").replace("#", "0x")
            banner_path = self.banner_var.get().strip()
            base_hex = self.BG_SCENES.get(self.scene_var.get(), ("#120e29",))[0].lstrip("#")
            mirror_expr = ",hflip" if self.mirror_bg_var.get() else ""

            for idx, st in enumerate(starts, 1):
                out_file = os.path.join(out_dir, f"clip_{idx:02d}.mp4")
                self.root.after(0, lambda i=idx, n=len(starts): self.log(f"Рендер {i}/{n}..."))

                cmd = [self.ff, "-y", "-ss", str(st), "-t", str(clip_len), "-i", src_path]
                bg_pick = self._pick_bg_video()
                if bg_pick:
                    cmd.extend(["-stream_loop", "-1", "-i", bg_pick])
                    fc = (
                        f"[0:v]scale={out_w}:{top_h}:force_original_aspect_ratio=increase,crop={out_w}:{top_h}[top];"
                        f"[1:v]scale={out_w}:{bot_h}:force_original_aspect_ratio=increase,crop={out_w}:{bot_h}{mirror_expr}[bot];"
                        f"[top][bot]vstack=inputs=2[v0]"
                    )
                else:
                    cmd.extend(["-f", "lavfi", "-i", f"color=c=0x{base_hex}:s={out_w}x{bot_h}:r=30:d={clip_len}"])
                    fc = (
                        f"[0:v]scale={out_w}:{top_h}:force_original_aspect_ratio=increase,crop={out_w}:{top_h}[top];"
                        f"[1:v]{mirror_expr.lstrip(',') if mirror_expr else 'null'}[bot];"
                        f"[top][bot]vstack=inputs=2[v0]"
                    )

                cur = "[v0]"
                next_idx = 2
                if banner_path and os.path.exists(banner_path):
                    cmd.extend(["-i", banner_path])
                    bw = int(out_w * 0.65)
                    fc += f";[{next_idx}:v]scale={bw}:-1[bnr];{cur}[bnr]overlay=(W-w)/2:{top_h}-h/2[v{next_idx}]"
                    cur = f"[v{next_idx}]"
                    next_idx += 1

                if txt_esc and font_file:
                    pos = self.pos_var.get()
                    y_expr = "60" if pos == "Сверху" else ("h-text_h-80" if pos == "Снизу" else f"{top_h}-text_h/2")
                    fc += (
                        f";{cur}drawtext=fontfile='{font_file}':text='{txt_esc}':"
                        f"fontcolor={col_ff}:fontsize=48:borderw=3:bordercolor=black:"
                        f"x=(w-text_w)/2:y={y_expr}[v{next_idx}]"
                    )
                    cur = f"[v{next_idx}]"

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

                res = run_cmd(cmd, text=True)
                if res.returncode == 0 and os.path.exists(out_file) and os.path.getsize(out_file) > 1024:
                    self.root.after(0, lambda f=os.path.basename(out_file): self.log(f"Готово: {f}"))
                else:
                    err = ((res.stderr or "").strip().splitlines() or ["Ошибка FFmpeg"])[-1]
                    self.root.after(0, lambda e=err: self.log(f"Ошибка: {e}"))

            self.root.after(0, lambda d=out_dir: self.log(f"Завершено! Папка: {d}"))
            if self.open_after_var.get():
                try:
                    os.startfile(out_dir)
                except Exception:
                    pass
        finally:
            self.running = False


def main():
    root = tk.Tk()
    ToonClipperStudio(root)
    root.mainloop()


if __name__ == "__main__":
    main()
