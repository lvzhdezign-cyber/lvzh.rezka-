import os
import sys
import re
import glob
import json
import math
import time
import shutil
import random
import hashlib
import tempfile
import threading
import subprocess
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Tuple, Optional, Callable
from urllib.request import urlopen, Request
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from PIL import Image, ImageTk, ImageDraw, ImageFilter, ImageEnhance
    HAS_PIL = True
except Exception:
    HAS_PIL = False

NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


# ==============================================================================
# 1. КОНСТАНТЫ, ТЕМЫ, СЦЕНЫ, ШРИФТЫ И ПРЕСЕТЫ
# ==============================================================================

APP_TITLE = "ToonCut Mega Studio // 9:16"
APP_VERSION = "4.2.0"

UI_SKINS: Dict[str, Dict[str, str]] = {
    "Мульт-Неон": {
        "bg": "#120d26",
        "card": "#1e163b",
        "card_alt": "#271d4d",
        "accent": "#ff4ecd",
        "accent_2": "#38bdf8",
        "title": "#facc15",
        "btn": "#352669",
        "btn_act": "#4b3694",
        "text": "#fff9ff",
        "muted": "#bfb3e8",
        "border": "#ff4ecd",
        "log_bg": "#0c081a",
        "log_fg": "#f5eaff",
    },
    "Карамель-Поп": {
        "bg": "#21111d",
        "card": "#34192d",
        "card_alt": "#45213c",
        "accent": "#fb7185",
        "accent_2": "#facc15",
        "title": "#fde047",
        "btn": "#572848",
        "btn_act": "#753560",
        "text": "#fff5f8",
        "muted": "#e8b9c8",
        "border": "#fb7185",
        "log_bg": "#150a12",
        "log_fg": "#ffe8f0",
    },
    "Кислотный Лайм": {
        "bg": "#091c17",
        "card": "#112e26",
        "card_alt": "#173d33",
        "accent": "#22d3ee",
        "accent_2": "#a3e635",
        "title": "#a3e635",
        "btn": "#1b4a3d",
        "btn_act": "#246654",
        "text": "#f0fdf9",
        "muted": "#9fd6c6",
        "border": "#a3e635",
        "log_bg": "#05120f",
        "log_fg": "#dcfff4",
    },
    "Космо-Аркада": {
        "bg": "#0b1224",
        "card": "#131e3b",
        "card_alt": "#1a2952",
        "accent": "#38bdf8",
        "accent_2": "#f472b6",
        "title": "#f472b6",
        "btn": "#213363",
        "btn_act": "#2d4687",
        "text": "#f0f8ff",
        "muted": "#a7c0eb",
        "border": "#38bdf8",
        "log_bg": "#070b17",
        "log_fg": "#e2f0ff",
    },
    "Аниме-Закат": {
        "bg": "#1e1029",
        "card": "#2e183d",
        "card_alt": "#3f2154",
        "accent": "#f472b6",
        "accent_2": "#fb923c",
        "title": "#fdba74",
        "btn": "#4d2766",
        "btn_act": "#69358c",
        "text": "#fff5fc",
        "muted": "#e5bde0",
        "border": "#f472b6",
        "log_bg": "#13091a",
        "log_fg": "#fce6f5",
    },
    "Золотой Мульт": {
        "bg": "#1b1409",
        "card": "#2b200e",
        "card_alt": "#3d2d14",
        "accent": "#f59e0b",
        "accent_2": "#38bdf8",
        "title": "#fde047",
        "btn": "#4f3a18",
        "btn_act": "#6b4f21",
        "text": "#fffbeb",
        "muted": "#e5d09e",
        "border": "#facc15",
        "log_bg": "#110c05",
        "log_fg": "#fff3cc",
    },
}

BG_SCENES: Dict[str, Tuple[str, str, List[str]]] = {
    "Шары: Неоновый дождь": ("#120d28", "balls", ["#ff4ecd", "#38bdf8", "#facc15", "#a855f7", "#4ade80", "#fb7185"]),
    "Шары: Конфетти-вечеринка": ("#1e0d22", "balls", ["#fb7185", "#fbbf24", "#34d399", "#60a5fa", "#f472b6", "#a3e635"]),
    "Шары: Кислотный неон": ("#092016", "balls", ["#a3e635", "#22d3ee", "#facc15", "#4ade80", "#38bdf8", "#2dd4bf"]),
    "Шары: Огненный поток": ("#240e0b", "balls", ["#fb923c", "#ef4444", "#facc15", "#f43f5e", "#fdba74", "#fb7185"]),
    "Шары: Космическая пыль": ("#0b1126", "balls", ["#818cf8", "#38bdf8", "#c084fc", "#2dd4bf", "#f472b6", "#fde047"]),
    "Шары: Пастель-мульт": ("#221426", "balls", ["#f9a8d4", "#93c5fd", "#fde68a", "#86efac", "#c4b5fd", "#fdba74"]),
    "Сабвей: Городской трек": ("#11182c", "subway", ["#f97316", "#38bdf8", "#facc15", "#ef4444", "#4ade80"]),
    "Сабвей: Ночной метрополитен": ("#0b0f1f", "subway", ["#22d3ee", "#f472b6", "#facc15", "#a855f7", "#38bdf8"]),
    "Сабвей: Солнечный экспресс": ("#24180b", "subway", ["#facc15", "#fb923c", "#ef4444", "#4ade80", "#38bdf8"]),
    "Сабвей: Кибер-путь": ("#0b1c26", "subway", ["#06b6d4", "#ec4899", "#eab308", "#8b5cf6", "#10b981"]),
    "Сабвей: Ретро-волна": ("#1b0e29", "subway", ["#f472b6", "#38bdf8", "#facc15", "#c084fc", "#fb923c"]),
    "Мини-игра: Пинбол-арена": ("#160e2c", "arcade", ["#ff4ecd", "#facc15", "#22d3ee", "#4ade80", "#fb7185"]),
    "Мини-игра: Змейка-неон": ("#0b1e18", "arcade", ["#4ade80", "#facc15", "#38bdf8", "#fb7185", "#c084fc"]),
    "Мини-игра: Прыжок по блокам": ("#1a1236", "arcade", ["#c084fc", "#f97316", "#22d3ee", "#fde047", "#4ade80"]),
    "Мини-игра: Космо-щит": ("#0c152b", "arcade", ["#38bdf8", "#f472b6", "#facc15", "#34d399", "#a78bfa"]),
    "Мини-игра: Турбо-слалом": ("#211119", "arcade", ["#fb7185", "#facc15", "#38bdf8", "#a3e635", "#fb923c"]),
}

TEXT_COLORS: Dict[str, str] = {
    "Жёлтый": "#facc15",
    "Белый": "#ffffff",
    "Розовый": "#ff4ecd",
    "Голубой": "#38bdf8",
    "Салатовый": "#a3e635",
    "Оранжевый": "#fb923c",
    "Фиолетовый": "#c084fc",
    "Коралловый": "#fb7185",
    "Бирюзовый": "#22d3ee",
    "Лимонный": "#fde047",
}

BORDER_COLORS: Dict[str, str] = {
    "Чёрный": "#000000",
    "Тёмно-фиолетовый": "#1e1035",
    "Тёмно-синий": "#09152b",
    "Тёмно-бордовый": "#2b0916",
    "Тёмно-зелёный": "#072117",
    "Белый": "#ffffff",
    "Неоново-розовый": "#ff4ecd",
}

FONTS: List[str] = [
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

RESOLUTIONS: Dict[str, Tuple[int, int]] = {
    "1080x1920 (Full HD)": (1080, 1920),
    "720x1280 (HD)": (720, 1280),
    "540x960 (Быстро)": (540, 960),
}

FPS_OPTIONS: List[str] = ["24", "30", "60"]
SHARE_OPTIONS: List[str] = ["25%", "35%", "45%", "50%", "60%", "70%"]
TEXT_POSITIONS: List[str] = ["На стыке", "Сверху", "Снизу", "По центру верха", "По центру низа"]
LAYOUT_OPTIONS: List[str] = ["Превью справа", "Превью слева"]
BG_MODES: List[str] = ["Случайный из папки", "По порядку из папки", "Выбранный ролик", "Встроенная сцена"]


@dataclass
class StudioConfig:
    skin: str = "Мульт-Неон"
    layout: str = "Превью справа"
    glare: bool = True
    glare_intensity: int = 35
    show_grid: bool = False
    show_badges: bool = True

    src_path: str = ""
    bg_dir: str = ""
    bg_file: str = ""
    bg_mode: str = "Случайный из папки"
    banner_path: str = ""
    out_dir: str = field(default_factory=lambda: os.path.join(os.path.expanduser("~"), "Desktop", "ToonCut_Clips"))

    scene: str = "Шары: Неоновый дождь"
    share: str = "50%"
    clip_len: int = 30
    clip_cnt: int = 5
    start_offset: float = 0.0

    text: str = ""
    font: str = "Comic Sans MS"
    font_size: int = 48
    text_color: str = "Жёлтый"
    border_color: str = "Чёрный"
    border_width: int = 4
    text_pos: str = "На стыке"
    text_box: bool = False

    resolution: str = "1080x1920 (Full HD)"
    fps: int = 30
    crf: int = 21
    preset: str = "veryfast"

    mirror_top: bool = False
    mirror_bg: bool = False
    mute_bg: bool = True
    bg_volume: float = 0.15
    main_volume: float = 1.0
    sharpen_top: bool = False
    open_after: bool = True
    prefix: str = "toon"


# ==============================================================================
# 2. СИСТЕМНЫЕ УТИЛИТЫ И FFmpeg / FFprobe
# ==============================================================================

class SystemTools:
    @staticmethod
    def run_hidden(cmd: List[str], timeout: Optional[int] = None, text: bool = False):
        return subprocess.run(
            cmd,
            capture_output=True,
            text=text,
            timeout=timeout,
            creationflags=NO_WINDOW,
        )

    @staticmethod
    def find_binaries() -> Tuple[Optional[str], Optional[str]]:
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        ff_candidates = [
            os.path.join(base_dir, "ffmpeg.exe"),
            os.path.join(base_dir, "_internal", "ffmpeg.exe"),
            os.path.join(os.getcwd(), "ffmpeg.exe"),
            shutil.which("ffmpeg"),
        ]
        fp_candidates = [
            os.path.join(base_dir, "ffprobe.exe"),
            os.path.join(base_dir, "_internal", "ffprobe.exe"),
            os.path.join(os.getcwd(), "ffprobe.exe"),
            shutil.which("ffprobe"),
        ]
        ff = next((p for p in ff_candidates if p and os.path.exists(p)), None)
        fp = next((p for p in fp_candidates if p and os.path.exists(p)), None)
        return ff, fp

    @staticmethod
    def safe_int(val: str, default: int, min_v: Optional[int] = None, max_v: Optional[int] = None) -> int:
        try:
            num = int(str(val).strip())
        except Exception:
            num = default
        if min_v is not None:
            num = max(min_v, num)
        if max_v is not None:
            num = min(max_v, num)
        return num

    @staticmethod
    def safe_float(val: str, default: float, min_v: Optional[float] = None, max_v: Optional[float] = None) -> float:
        try:
            num = float(str(val).strip().replace(",", "."))
        except Exception:
            num = default
        if min_v is not None:
            num = max(min_v, num)
        if max_v is not None:
            num = min(max_v, num)
        return num

    @staticmethod
    def format_seconds(sec: float) -> str:
        sec = max(0, int(sec))
        m, s = divmod(sec, 60)
        h, m = divmod(m, 60)
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        return f"{m:02d}:{s:02d}"

    @staticmethod
    def file_checksum(path: str) -> str:
        if not path or not os.path.exists(path):
            return ""
        h = hashlib.md5()
        with open(path, "rb") as f:
            chunk = f.read(65536)
            while chunk:
                h.update(chunk)
                chunk = f.read(65536)
        return h.hexdigest()[:8]


class MediaProbe:
    @staticmethod
    def extract_youtube_id(url: str) -> Optional[str]:
        if not url:
            return None
        patterns = [
            r"youtu\.be/([A-Za-z0-9_-]{6,})",
            r"[?&]v=([A-Za-z0-9_-]{6,})",
            r"shorts/([A-Za-z0-9_-]{6,})",
            r"embed/([A-Za-z0-9_-]{6,})",
            r"live/([A-Za-z0-9_-]{6,})",
        ]
        for pat in patterns:
            m = re.search(pat, url)
            if m:
                return m.group(1)
        return None

    @staticmethod
    def download_youtube_thumb(video_id: str, out_jpg: str) -> bool:
        sizes = ("maxresdefault.jpg", "sddefault.jpg", "hqdefault.jpg", "mqdefault.jpg")
        for size in sizes:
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

    @staticmethod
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
        SystemTools.run_hidden(cmd, timeout=20)
        return os.path.exists(out_jpg) and os.path.getsize(out_jpg) > 512

    @staticmethod
    def probe_duration(video_file: str, fp_bin: str) -> float:
        if not video_file or not fp_bin or not os.path.exists(video_file):
            return 0.0
        cmd = [
            fp_bin, "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            video_file,
        ]
        res = SystemTools.run_hidden(cmd, timeout=20, text=True)
        try:
            return max(0.0, float((res.stdout or "").strip()))
        except Exception:
            return 0.0

    @staticmethod
    def probe_dimensions(video_file: str, fp_bin: str) -> Tuple[int, int]:
        if not video_file or not fp_bin or not os.path.exists(video_file):
            return 0, 0
        cmd = [
            fp_bin, "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "csv=s=x:p=0",
            video_file,
        ]
        res = SystemTools.run_hidden(cmd, timeout=15, text=True)
        raw = (res.stdout or "").strip().splitlines()
        if raw and "x" in raw[0]:
            parts = raw[0].split("x", 1)
            return SystemTools.safe_int(parts[0], 0), SystemTools.safe_int(parts[1], 0)
        return 0, 0


class TextFilterHelper:
    FONT_FILES = {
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

    @classmethod
    def find_font_path(cls, font_name: str) -> Optional[str]:
        candidates_dirs = [
            r"C:\Windows\Fonts",
            "/usr/share/fonts/truetype/dejavu",
            "/System/Library/Fonts",
        ]
        target_name = cls.FONT_FILES.get(font_name, "comic.ttf")
        for fdir in candidates_dirs:
            if not os.path.isdir(fdir):
                continue
            full = os.path.join(fdir, target_name)
            if os.path.exists(full):
                return full.replace("\\", "/").replace(":", "\\:")
            fallback = os.path.join(fdir, "arial.ttf")
            if os.path.exists(fallback):
                return fallback.replace("\\", "/").replace(":", "\\:")
            for root_d, _dirs, files in os.walk(fdir):
                for fn in files:
                    if fn.lower().endswith((".ttf", ".otf")):
                        return os.path.join(root_d, fn).replace("\\", "/").replace(":", "\\:")
        return None

    @staticmethod
    def escape_text(text: str) -> str:
        return (
            text.replace("\\", "\\\\")
            .replace(":", "\\:")
            .replace("'", "\\'")
            .replace("[", "\\[")
            .replace("]", "\\]")
            .replace("%", "\\%")
        )

    @staticmethod
    def hex_to_ff_color(hex_color: str) -> str:
        clean = (hex_color or "#facc15").strip().lstrip("#")
        if len(clean) == 3:
            clean = "".join(ch * 2 for ch in clean)
        if len(clean) != 6:
            clean = "facc15"
        return f"0x{clean}"


# ==============================================================================
# 3. МЕНЕДЖЕР ФОНОВ, ПЛАНИРОВЩИК НАРЕЗКИ И СБОРЩИК КОМАНД FFmpeg
# ==============================================================================

class BackgroundLibrary:
    VIDEO_EXTS = ("*.mp4", "*.mov", "*.mkv", "*.webm", "*.avi", "*.m4v")

    def __init__(self):
        self.files: List[str] = []
        self.folder: str = ""
        self._seq_index: int = 0

    def scan(self, folder: str) -> List[str]:
        self.folder = (folder or "").strip()
        self.files = []
        self._seq_index = 0
        if self.folder and os.path.isdir(self.folder):
            found = []
            for ext in self.VIDEO_EXTS:
                found.extend(glob.glob(os.path.join(self.folder, ext)))
                found.extend(glob.glob(os.path.join(self.folder, ext.upper())))
            self.files = sorted(set(found))
        return self.files

    def pick_file(self, mode: str, chosen_name: str) -> Optional[str]:
        if not self.files:
            return None
        if mode == "Выбранный ролик" and chosen_name:
            for f in self.files:
                if os.path.basename(f) == chosen_name:
                    return f
        if mode == "По порядку из папки":
            item = self.files[self._seq_index % len(self.files)]
            self._seq_index += 1
            return item
        return random.choice(self.files)


class ClipTimelinePlanner:
    @staticmethod
    def compute_starts(total_dur: float, clip_len: int, clip_cnt: int, start_offset: float = 0.0) -> List[float]:
        safe_len = max(3, clip_len)
        safe_cnt = max(1, clip_cnt)
        effective_start = max(0.0, min(start_offset, max(0.0, total_dur - safe_len)))
        usable_dur = max(0.0, total_dur - effective_start)

        if usable_dur <= safe_len or safe_cnt == 1:
            return [round(effective_start, 2)]

        span = max(0.0, usable_dur - safe_len)
        step = span / (safe_cnt - 1)
        return [round(effective_start + i * step, 2) for i in range(safe_cnt)]


class RenderCommandBuilder:
    @staticmethod
    def build(
        ff_bin: str,
        src_path: str,
        out_file: str,
        start_sec: float,
        clip_len: int,
        out_w: int,
        out_h: int,
        top_h: int,
        bot_h: int,
        fps: int,
        crf: int,
        preset: str,
        bg_video: Optional[str],
        fallback_hex: str,
        banner_path: str,
        text_raw: str,
        font_name: str,
        font_size: int,
        text_hex: str,
        border_hex: str,
        border_w: int,
        text_pos: str,
        text_box: bool,
        mirror_top: bool,
        mirror_bg: bool,
        sharpen_top: bool,
        mute_bg: bool,
        bg_vol: float,
        main_vol: float,
    ) -> List[str]:
        cmd: List[str] = [
            ff_bin, "-y",
            "-ss", str(max(0.0, start_sec)),
            "-t", str(max(3, clip_len)),
            "-i", src_path,
        ]

        top_filters = [
            f"scale={out_w}:{top_h}:force_original_aspect_ratio=increase",
            f"crop={out_w}:{top_h}",
        ]
        if mirror_top:
            top_filters.append("hflip")
        if sharpen_top:
            top_filters.append("unsharp=5:5:0.8:5:5:0.0")
        top_filters.append(f"fps={fps}")

        bg_filters = [
            f"scale={out_w}:{bot_h}:force_original_aspect_ratio=increase",
            f"crop={out_w}:{bot_h}",
        ]
        if mirror_bg:
            bg_filters.append("hflip")
        bg_filters.append(f"fps={fps}")

        if bg_video and os.path.exists(bg_video):
            cmd.extend(["-stream_loop", "-1", "-i", bg_video])
            fc = (
                f"[0:v]{','.join(top_filters)}[top];"
                f"[1:v]{','.join(bg_filters)}[bot];"
                f"[top][bot]vstack=inputs=2[v0]"
            )
        else:
            clean_hex = fallback_hex.lstrip("#")
            cmd.extend(["-f", "lavfi", "-i", f"color=c=0x{clean_hex}:s={out_w}x{bot_h}:r={fps}:d={clip_len}"])
            bot_color_chain = ["hflip", f"fps={fps}"] if mirror_bg else [f"fps={fps}"]
            fc = (
                f"[0:v]{','.join(top_filters)}[top];"
                f"[1:v]{','.join(bot_color_chain)}[bot];"
                f"[top][bot]vstack=inputs=2[v0]"
            )

        cur_label = "[v0]"
        next_idx = 2

        if banner_path and os.path.exists(banner_path):
            cmd.extend(["-i", banner_path])
            bw = int(out_w * 0.65)
            fc += (
                f";[{next_idx}:v]scale={bw}:-1[bnr];"
                f"{cur_label}[bnr]overlay=(W-w)/2:{top_h}-h/2[v{next_idx}]"
            )
            cur_label = f"[v{next_idx}]"
            next_idx += 1

        clean_text = (text_raw or "").strip()
        font_path = TextFilterHelper.find_font_path(font_name)
        if clean_text and font_path:
            esc_txt = TextFilterHelper.escape_text(clean_text)
            fg_ff = TextFilterHelper.hex_to_ff_color(text_hex)
            bg_ff = TextFilterHelper.hex_to_ff_color(border_hex)
            sz = max(16, min(140, font_size))
            bw = max(0, min(12, border_w))

            if text_pos == "Сверху":
                y_expr = "64"
            elif text_pos == "Снизу":
                y_expr = "h-text_h-84"
            elif text_pos == "По центру верха":
                y_expr = f"{max(20, top_h // 2 - sz // 2)}"
            elif text_pos == "По центру низа":
                y_expr = f"{top_h + max(20, bot_h // 2 - sz // 2)}"
            else:
                y_expr = f"{top_h}-text_h/2"

            box_part = ":box=1:boxcolor=black@0.45:boxborderw=10" if text_box else ""
            fc += (
                f";{cur_label}drawtext=fontfile='{font_path}':text='{esc_txt}':"
                f"fontcolor={fg_ff}:fontsize={sz}:borderw={bw}:bordercolor={bg_ff}"
                f"{box_part}:x=(w-text_w)/2:y={y_expr}[v{next_idx}]"
            )
            cur_label = f"[v{next_idx}]"
            next_idx += 1

        has_bg_video = bool(bg_video and os.path.exists(bg_video))
        if has_bg_video and not mute_bg:
            af = (
                f"[0:a?]volume={main_vol:.2f}[a0];"
                f"[1:a?]volume={bg_vol:.2f}[a1];"
                f"[a0][a1]amix=inputs=2:duration=shortest[aout]"
            )
            cmd.extend([
                "-filter_complex", f"{fc};{af}",
                "-map", cur_label,
                "-map", "[aout]?",
            ])
        else:
            if abs(main_vol - 1.0) > 0.01:
                cmd.extend([
                    "-filter_complex", f"{fc};[0:a?]volume={main_vol:.2f}[aout]",
                    "-map", cur_label,
                    "-map", "[aout]?",
                ])
            else:
                cmd.extend([
                    "-filter_complex", fc,
                    "-map", cur_label,
                    "-map", "0:a?",
                ])

        cmd.extend([
            "-c:v", "libx264",
            "-preset", preset,
            "-crf", str(max(14, min(32, crf))),
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "160k",
            "-shortest",
            out_file,
        ])
        return cmd


# ==============================================================================
# 4. РЕНДЕРЕР ЖИВОГО ПРЕВЬЮ 9:16 (ШАРЫ, САБВЕЙ, МИНИ-ИГРЫ, БЛИКИ)
# ==============================================================================

class PreviewCanvasRenderer:
    def __init__(self, canvas: tk.Canvas, width: int = 272, height: int = 484):
        self.canvas = canvas
        self.width = width
        self.height = height
        self.top_tk: Optional[ImageTk.PhotoImage] = None

    def render(
        self,
        phase: float,
        top_pil: Optional[Image.Image],
        scene_name: str,
        share_str: str,
        skin_cfg: Dict[str, str],
        glare_enabled: bool,
        glare_intensity: int,
        show_grid: bool,
        show_badges: bool,
        mirror_top: bool,
        mirror_bg: bool,
        text_str: str,
        font_name: str,
        font_size: int,
        text_hex: str,
        border_hex: str,
        text_pos: str,
    ):
        w, h = self.width, self.height
        self.canvas.delete("all")

        share_map = {
            "25%": 0.25,
            "35%": 0.35,
            "45%": 0.45,
            "50%": 0.50,
            "60%": 0.60,
            "70%": 0.70,
        }
        bot_ratio = share_map.get(share_str, 0.50)
        bot_h = int(h * bot_ratio)
        top_h = max(40, h - bot_h)

        # Верхний слой
        if HAS_PIL and top_pil is not None:
            im = top_pil.copy().resize((w, top_h))
            if mirror_top:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            self.top_tk = ImageTk.PhotoImage(im)
            self.canvas.create_image(0, 0, anchor="nw", image=self.top_tk)
        else:
            self.canvas.create_rectangle(0, 0, w, top_h, fill="#191230", outline="")
            self.canvas.create_text(
                w // 2, top_h // 2 - 8,
                text="ВИДЕО СВЕРХУ",
                fill="#e9e0ff",
                font=("Comic Sans MS", 11, "bold"),
            )
            if show_badges:
                self.canvas.create_text(
                    w // 2, top_h // 2 + 14,
                    text="Вставь ссылку или выбери файл",
                    fill="#9b8ec9",
                    font=("Comic Sans MS", 8),
                )

        # Нижний слой
        base_col, kind, palette = BG_SCENES.get(
            scene_name, ("#120d28", "balls", ["#ff4ecd", "#38bdf8", "#facc15"])
        )
        self.canvas.create_rectangle(0, top_h, w, h, fill=base_col, outline="")

        if kind == "subway":
            self._draw_subway_scene(w, top_h, h, bot_h, phase, palette, mirror_bg)
        elif kind == "arcade":
            self._draw_arcade_scene(w, top_h, h, bot_h, phase, palette, mirror_bg)
        else:
            self._draw_balls_scene(w, top_h, h, bot_h, phase, palette, mirror_bg)

        if show_grid:
            for gx in range(0, w, 44):
                self.canvas.create_line(gx, 0, gx, h, fill="#ffffff", stipple="gray12", width=1)
            for gy in range(0, h, 44):
                self.canvas.create_line(0, gy, w, gy, fill="#ffffff", stipple="gray12", width=1)

        if glare_enabled:
            self._draw_glare(w, h, phase, glare_intensity)

        self.canvas.create_line(0, top_h, w, top_h, fill=skin_cfg["accent"], width=2)

        clean_txt = (text_str or "").strip()
        if clean_txt:
            preview_sz = max(10, min(22, int(font_size * 0.34)))
            if text_pos == "Сверху":
                ty = 26
            elif text_pos == "Снизу":
                ty = h - 28
            elif text_pos == "По центру верха":
                ty = max(20, top_h // 2)
            elif text_pos == "По центру низа":
                ty = top_h + max(20, bot_h // 2)
            else:
                ty = top_h

            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                self.canvas.create_text(
                    w // 2 + dx, ty + dy,
                    text=clean_txt,
                    fill=border_hex,
                    font=(font_name or "Comic Sans MS", preview_sz, "bold"),
                    width=w - 22,
                )
            self.canvas.create_text(
                w // 2, ty,
                text=clean_txt,
                fill=text_hex,
                font=(font_name or "Comic Sans MS", preview_sz, "bold"),
                width=w - 22,
            )

    def _draw_subway_scene(self, w: int, top_h: int, h: int, bot_h: int, phase: float, palette: List[str], mirror_bg: bool):
        for lane in (1, 2, 3):
            lx = int(w * lane / 4)
            if mirror_bg:
                lx = w - lx
            self.canvas.create_line(lx, top_h, lx, h, fill="#41527a", width=2)

        ties = max(3, bot_h // 48)
        for i in range(ties):
            ty = top_h + int(((phase * 38 + i * 52) % max(24, bot_h)))
            self.canvas.create_line(0, ty, w, ty, fill="#24304d", width=1)

        # Монетки на рельсах
        for c_idx in range(3):
            lane = ((c_idx + int(phase * 0.35)) % 3) + 1
            cx = int(w * lane / 4)
            if mirror_bg:
                cx = w - cx
            cy = top_h + int(((phase * 46 + c_idx * 75) % max(30, bot_h - 20))) + 10
            self.canvas.create_oval(cx - 6, cy - 6, cx + 6, cy + 6, fill="#facc15", outline="#ffffff", width=1)

        # Бегун
        run_lane = (int(phase * 0.55) % 3) + 1
        rx = int(w * run_lane / 4)
        if mirror_bg:
            rx = w - rx
        jump = abs(((phase * 1.5) % 2.0) - 1.0) * 18
        ry = h - 42 - int(jump)
        r_col = palette[0] if palette else "#f97316"
        self.canvas.create_oval(rx - 13, ry - 13, rx + 13, ry + 13, fill=r_col, outline="#ffffff", width=2)

    def _draw_arcade_scene(self, w: int, top_h: int, h: int, bot_h: int, phase: float, palette: List[str], mirror_bg: bool):
        rows = max(3, min(6, len(palette)))
        for idx in range(rows):
            col = palette[idx % len(palette)]
            bx = int(w * (0.2 + 0.18 * (idx % 4)))
            if mirror_bg:
                bx = w - bx
            by = top_h + 26 + ((idx * 42 + int(phase * 26)) % max(32, bot_h - 48))
            if idx % 2 == 0:
                self.canvas.create_rectangle(bx - 18, by - 9, bx + 18, by + 9, fill=col, outline="#ffffff", width=2)
            else:
                self.canvas.create_oval(bx - 12, by - 12, bx + 12, by + 12, fill=col, outline="#ffffff", width=2)

    def _draw_balls_scene(self, w: int, top_h: int, h: int, bot_h: int, phase: float, palette: List[str], mirror_bg: bool):
        count = max(4, len(palette))
        for idx in range(count):
            col = palette[idx % len(palette)]
            wave = math.sin(phase * 1.4 + idx * 0.9) * 16
            bx = int(w * (0.15 + 0.70 * ((idx + 0.5) / count)) + wave)
            if mirror_bg:
                bx = w - bx
            by = top_h + int(bot_h * (0.2 + 0.6 * ((idx * 0.37 + phase * 0.08) % 1.0)))
            radius = 11 + (idx % 3) * 4
            self.canvas.create_oval(bx - radius, by - radius, bx + radius, by + radius, fill=col, outline="#ffffff", width=2)

    def _draw_glare(self, w: int, h: int, phase: float, intensity: int):
        stipple = "gray50" if intensity >= 60 else ("gray25" if intensity >= 25 else "gray12")
        gx = int((phase * 32) % (w + 120)) - 60
        self.canvas.create_polygon(
            gx, 0,
            gx + 34, 0,
            gx - 28, h,
            gx - 62, h,
            fill="#ffffff",
            stipple=stipple,
            outline="",
        )
        gx2 = int(((phase * 20 + 130) % (w + 140))) - 70
        self.canvas.create_polygon(
            gx2, 0,
            gx2 + 12, 0,
            gx2 - 42, h,
            gx2 - 54, h,
            fill="#ffffff",
            stipple="gray12",
            outline="",
        )


# ==============================================================================
# 5. ГЛАВНОЕ ОКНО ПРИЛОЖЕНИЯ (ВКЛАДКИ, НАСТРОЙКИ, ОЧЕРЕДЬ И ЛОГ)
# ==============================================================================

class ToonClipperMegaApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_TITLE} v{APP_VERSION}")
        self.root.geometry("1280x820")
        self.root.minsize(1080, 700)

        self.tmp_dir = tempfile.mkdtemp(prefix="tooncut_mega_")
        self.ff, self.fp = SystemTools.find_binaries()
        self.bg_lib = BackgroundLibrary()
        self.top_pil: Optional[Image.Image] = None
        self.running = False
        self.phase = 0.0
        self.job_queue: List[StudioConfig] = []

        self._bind_variables()
        self._build_layout()
        self._apply_skin()
        self._refresh_bg_combo()
        self._schedule_animation()
        self._log_startup_info()

    def _bind_variables(self):
        cfg = StudioConfig()
        self.skin_var = tk.StringVar(value=cfg.skin)
        self.layout_var = tk.StringVar(value=cfg.layout)
        self.glare_var = tk.BooleanVar(value=cfg.glare)
        self.glare_int_var = tk.StringVar(value=str(cfg.glare_intensity))
        self.grid_var = tk.BooleanVar(value=cfg.show_grid)
        self.badges_var = tk.BooleanVar(value=cfg.show_badges)

        self.src_var = tk.StringVar(value=cfg.src_path)
        self.bg_dir_var = tk.StringVar(value=cfg.bg_dir)
        self.bg_mode_var = tk.StringVar(value=cfg.bg_mode)
        self.bg_file_var = tk.StringVar(value=cfg.bg_file)
        self.banner_var = tk.StringVar(value=cfg.banner_path)
        self.out_dir_var = tk.StringVar(value=cfg.out_dir)
        self.prefix_var = tk.StringVar(value=cfg.prefix)

        self.scene_var = tk.StringVar(value=cfg.scene)
        self.share_var = tk.StringVar(value=cfg.share)
        self.len_var = tk.StringVar(value=str(cfg.clip_len))
        self.cnt_var = tk.StringVar(value=str(cfg.clip_cnt))
        self.offset_var = tk.StringVar(value=str(cfg.start_offset))

        self.txt_var = tk.StringVar(value=cfg.text)
        self.font_var = tk.StringVar(value=cfg.font)
        self.font_sz_var = tk.StringVar(value=str(cfg.font_size))
        self.txt_col_var = tk.StringVar(value=cfg.text_color)
        self.brd_col_var = tk.StringVar(value=cfg.border_color)
        self.brd_w_var = tk.StringVar(value=str(cfg.border_width))
        self.txt_pos_var = tk.StringVar(value=cfg.text_pos)
        self.txt_box_var = tk.BooleanVar(value=cfg.text_box)

        self.res_var = tk.StringVar(value=cfg.resolution)
        self.fps_var = tk.StringVar(value=str(cfg.fps))
        self.crf_var = tk.StringVar(value=str(cfg.crf))
        self.preset_var = tk.StringVar(value=cfg.preset)

        self.mirror_top_var = tk.BooleanVar(value=cfg.mirror_top)
        self.mirror_bg_var = tk.BooleanVar(value=cfg.mirror_bg)
        self.mute_bg_var = tk.BooleanVar(value=cfg.mute_bg)
        self.bg_vol_var = tk.StringVar(value=str(cfg.bg_volume))
        self.main_vol_var = tk.StringVar(value=str(cfg.main_volume))
        self.sharpen_top_var = tk.BooleanVar(value=cfg.sharpen_top)
        self.open_after_var = tk.BooleanVar(value=cfg.open_after)

    def _build_layout(self):
        self.outer = ttk.Frame(self.root, padding=12)
        self.outer.pack(fill="both", expand=True)
        self.outer.columnconfigure(0, weight=3)
        self.outer.columnconfigure(1, weight=2)
        self.outer.rowconfigure(0, weight=1)

        self.left_col = ttk.Frame(self.outer)
        self.right_col = ttk.Frame(self.outer, style="Card.TFrame", padding=14)
        self._place_columns()

        self.notebook = ttk.Notebook(self.left_col)
        self.notebook.pack(fill="both", expand=True, pady=(0, 10))

        self.tab_main = ttk.Frame(self.notebook, style="Card.TFrame", padding=12)
        self.tab_style = ttk.Frame(self.notebook, style="Card.TFrame", padding=12)
        self.tab_render = ttk.Frame(self.notebook, style="Card.TFrame", padding=12)
        self.tab_queue = ttk.Frame(self.notebook, style="Card.TFrame", padding=12)

        self.notebook.add(self.tab_main, text="  Нарезка и фоны  ")
        self.notebook.add(self.tab_style, text="  Дизайн, текст и блики  ")
        self.notebook.add(self.tab_render, text="  Видео и звук  ")
        self.notebook.add(self.tab_queue, text="  Очередь и пресеты  ")

        self._build_tab_main()
        self._build_tab_style()
        self._build_tab_render()
        self._build_tab_queue()

        # Главная кнопка запуска
        self.cut_btn = ttk.Button(self.left_col, text="Нарезать ролики", style="Cut.TButton", command=self.start_render)
        self.cut_btn.pack(fill="x", pady=(0, 8))

        # Лог
        log_card = ttk.Frame(self.left_col, style="Card.TFrame", padding=10)
        log_card.pack(fill="both", expand=False)
        log_top = ttk.Frame(log_card, style="Card.TFrame")
        log_top.pack(fill="x")
        ttk.Label(log_top, text="Журнал работы", style="Head.TLabel").pack(side="left")
        ttk.Button(log_top, text="Очистить лог", command=self.clear_log).pack(side="right")

        self.log_text = tk.Text(log_card, height=6, relief="flat", font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True, pady=(6, 0))

        # Правая колонка с превью 9:16
        ttk.Label(self.right_col, text="Живое превью 9:16", style="Head.TLabel").pack(anchor="w", pady=(0, 8))
        self.canvas = tk.Canvas(self.right_col, width=272, height=484, highlightthickness=2)
        self.canvas.pack(anchor="center")
        self.renderer = PreviewCanvasRenderer(self.canvas, 272, 484)

        self.status_lbl = ttk.Label(self.right_col, text="Готово", style="Muted.TLabel")
        self.status_lbl.pack(anchor="center", pady=(8, 0))

        quick_row = ttk.Frame(self.right_col, style="Card.TFrame")
        quick_row.pack(fill="x", pady=(8, 0))
        ttk.Button(quick_row, text="Обновить кадр", command=self.refresh_source_preview).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ttk.Button(quick_row, text="Открыть папку", command=self.open_output_folder).pack(side="left", expand=True, fill="x", padx=(4, 0))

    def _build_tab_main(self):
        f = self.tab_main
        f.columnconfigure(1, weight=1)

        ttk.Label(f, text="Видео или ссылка", style="Sub.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        e_src = ttk.Entry(f, textvariable=self.src_var)
        e_src.grid(row=0, column=1, sticky="ew", padx=(0, 6), pady=4)
        e_src.bind("<FocusOut>", lambda _e: self.refresh_source_preview())
        e_src.bind("<Return>", lambda _e: self.refresh_source_preview())
        ttk.Button(f, text="Файл", command=self.pick_video).grid(row=0, column=2, pady=4)

        ttk.Label(f, text="Папка фонов", style="Sub.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(f, textvariable=self.bg_dir_var).grid(row=1, column=1, sticky="ew", padx=(0, 6), pady=4)
        ttk.Button(f, text="Папка", command=self.pick_bg_dir).grid(row=1, column=2, pady=4)

        ttk.Label(f, text="Режим фона", style="Sub.TLabel").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(f, textvariable=self.bg_mode_var, values=BG_MODES, state="readonly").grid(row=2, column=1, columnspan=2, sticky="ew", pady=4)

        ttk.Label(f, text="Ролик из папки", style="Sub.TLabel").grid(row=3, column=0, sticky="w", padx=(0, 8), pady=4)
        self.bg_file_combo = ttk.Combobox(f, textvariable=self.bg_file_var, values=[""], state="readonly")
        self.bg_file_combo.grid(row=3, column=1, columnspan=2, sticky="ew", pady=4)

        ttk.Label(f, text="Встроенная сцена", style="Sub.TLabel").grid(row=4, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(f, textvariable=self.scene_var, values=list(BG_SCENES.keys()), state="readonly").grid(row=4, column=1, columnspan=2, sticky="ew", pady=4)

        ttk.Label(f, text="Баннер (PNG/JPG)", style="Sub.TLabel").grid(row=5, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(f, textvariable=self.banner_var).grid(row=5, column=1, sticky="ew", padx=(0, 6), pady=4)
        ttk.Button(f, text="Баннер", command=self.pick_banner).grid(row=5, column=2, pady=4)

        ttk.Label(f, text="Папка сохранения", style="Sub.TLabel").grid(row=6, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(f, textvariable=self.out_dir_var).grid(row=6, column=1, sticky="ew", padx=(0, 6), pady=4)
        ttk.Button(f, text="Куда", command=self.pick_out_dir).grid(row=6, column=2, pady=4)

        grid_small = ttk.Frame(f, style="Card.TFrame")
        grid_small.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        for c in (1, 3, 5):
            grid_small.columnconfigure(c, weight=1)

        ttk.Label(grid_small, text="Доля низа", style="Sub.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Combobox(grid_small, textvariable=self.share_var, values=SHARE_OPTIONS, state="readonly", width=7).grid(row=0, column=1, sticky="w", padx=(4, 10))

        ttk.Label(grid_small, text="Длина (сек)", style="Sub.TLabel").grid(row=0, column=2, sticky="w")
        ttk.Entry(grid_small, textvariable=self.len_var, width=7).grid(row=0, column=3, sticky="w", padx=(4, 10))

        ttk.Label(grid_small, text="Кол-во", style="Sub.TLabel").grid(row=0, column=4, sticky="w")
        ttk.Entry(grid_small, textvariable=self.cnt_var, width=7).grid(row=0, column=5, sticky="w", padx=(4, 0))

        ttk.Label(grid_small, text="Старт (сек)", style="Sub.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(grid_small, textvariable=self.offset_var, width=7).grid(row=1, column=1, sticky="w", padx=(4, 10), pady=(8, 0))

        ttk.Label(grid_small, text="Префикс", style="Sub.TLabel").grid(row=1, column=2, sticky="w", pady=(8, 0))
        ttk.Entry(grid_small, textvariable=self.prefix_var, width=10).grid(row=1, column=3, columnspan=3, sticky="ew", padx=(4, 0), pady=(8, 0))

    def _build_tab_style(self):
        f = self.tab_style
        f.columnconfigure(1, weight=1)
        f.columnconfigure(3, weight=1)

        ttk.Label(f, text="Тема окна", style="Sub.TLabel").grid(row=0, column=0, sticky="w", pady=4)
        cb_skin = ttk.Combobox(f, textvariable=self.skin_var, values=list(UI_SKINS.keys()), state="readonly")
        cb_skin.grid(row=0, column=1, sticky="ew", padx=(4, 10), pady=4)
        cb_skin.bind("<<ComboboxSelected>>", lambda _e: self._apply_skin())

        ttk.Label(f, text="Раскладка", style="Sub.TLabel").grid(row=0, column=2, sticky="w", pady=4)
        cb_lay = ttk.Combobox(f, textvariable=self.layout_var, values=LAYOUT_OPTIONS, state="readonly")
        cb_lay.grid(row=0, column=3, sticky="ew", padx=(4, 0), pady=4)
        cb_lay.bind("<<ComboboxSelected>>", lambda _e: self._place_columns())

        ttk.Checkbutton(f, text="Блики в превью", variable=self.glare_var).grid(row=1, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Label(f, text="Яркость бликов", style="Sub.TLabel").grid(row=1, column=2, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.glare_int_var, width=8).grid(row=1, column=3, sticky="w", padx=(4, 0), pady=4)

        ttk.Checkbutton(f, text="Сетка направляющих", variable=self.grid_var).grid(row=2, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Checkbutton(f, text="Подсказки в пустом окне", variable=self.badges_var).grid(row=2, column=2, columnspan=2, sticky="w", pady=4)

        ttk.Separator(f, orient="horizontal").grid(row=3, column=0, columnspan=4, sticky="ew", pady=8)

        ttk.Label(f, text="Текст ролика", style="Sub.TLabel").grid(row=4, column=0, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.txt_var).grid(row=4, column=1, columnspan=3, sticky="ew", padx=(4, 0), pady=4)

        ttk.Label(f, text="Шрифт", style="Sub.TLabel").grid(row=5, column=0, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.font_var, values=FONTS, state="readonly").grid(row=5, column=1, sticky="ew", padx=(4, 10), pady=4)

        ttk.Label(f, text="Размер", style="Sub.TLabel").grid(row=5, column=2, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.font_sz_var, width=8).grid(row=5, column=3, sticky="w", padx=(4, 0), pady=4)

        ttk.Label(f, text="Цвет текста", style="Sub.TLabel").grid(row=6, column=0, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.txt_col_var, values=list(TEXT_COLORS.keys()), state="readonly").grid(row=6, column=1, sticky="ew", padx=(4, 10), pady=4)

        ttk.Label(f, text="Обводка", style="Sub.TLabel").grid(row=6, column=2, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.brd_col_var, values=list(BORDER_COLORS.keys()), state="readonly").grid(row=6, column=3, sticky="ew", padx=(4, 0), pady=4)

        ttk.Label(f, text="Позиция", style="Sub.TLabel").grid(row=7, column=0, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.txt_pos_var, values=TEXT_POSITIONS, state="readonly").grid(row=7, column=1, sticky="ew", padx=(4, 10), pady=4)

        ttk.Label(f, text="Толщина обводки", style="Sub.TLabel").grid(row=7, column=2, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.brd_w_var, width=8).grid(row=7, column=3, sticky="w", padx=(4, 0), pady=4)

        ttk.Checkbutton(f, text="Полупрозрачная плашка под текстом", variable=self.txt_box_var).grid(row=8, column=0, columnspan=4, sticky="w", pady=(6, 0))

    def _build_tab_render(self):
        f = self.tab_render
        f.columnconfigure(1, weight=1)
        f.columnconfigure(3, weight=1)

        ttk.Label(f, text="Разрешение", style="Sub.TLabel").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.res_var, values=list(RESOLUTIONS.keys()), state="readonly").grid(row=0, column=1, sticky="ew", padx=(4, 10), pady=4)

        ttk.Label(f, text="FPS", style="Sub.TLabel").grid(row=0, column=2, sticky="w", pady=4)
        ttk.Combobox(f, textvariable=self.fps_var, values=FPS_OPTIONS, state="readonly").grid(row=0, column=3, sticky="ew", padx=(4, 0), pady=4)

        ttk.Label(f, text="Качество (CRF)", style="Sub.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.crf_var, width=8).grid(row=1, column=1, sticky="w", padx=(4, 10), pady=4)

        ttk.Label(f, text="Пресет x264", style="Sub.TLabel").grid(row=1, column=2, sticky="w", pady=4)
        ttk.Combobox(
            f,
            textvariable=self.preset_var,
            values=["ultrafast", "superfast", "veryfast", "faster", "fast", "medium"],
            state="readonly",
        ).grid(row=1, column=3, sticky="ew", padx=(4, 0), pady=4)

        ttk.Checkbutton(f, text="Зеркалить верхнее видео", variable=self.mirror_top_var).grid(row=2, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Checkbutton(f, text="Зеркалить нижний фон", variable=self.mirror_bg_var).grid(row=2, column=2, columnspan=2, sticky="w", pady=4)

        ttk.Checkbutton(f, text="Усилить резкость верха", variable=self.sharpen_top_var).grid(row=3, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Checkbutton(f, text="Выключить звук нижнего фона", variable=self.mute_bg_var).grid(row=3, column=2, columnspan=2, sticky="w", pady=4)

        ttk.Label(f, text="Громкость верха", style="Sub.TLabel").grid(row=4, column=0, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.main_vol_var, width=8).grid(row=4, column=1, sticky="w", padx=(4, 10), pady=4)

        ttk.Label(f, text="Громкость фона", style="Sub.TLabel").grid(row=4, column=2, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.bg_vol_var, width=8).grid(row=4, column=3, sticky="w", padx=(4, 0), pady=4)

        ttk.Checkbutton(f, text="Открывать папку после завершения", variable=self.open_after_var).grid(row=5, column=0, columnspan=4, sticky="w", pady=(8, 0))

    def _build_tab_queue(self):
        f = self.tab_queue
        f.columnconfigure(0, weight=1)
        f.rowconfigure(2, weight=1)

        preset_bar = ttk.Frame(f, style="Card.TFrame")
        preset_bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(preset_bar, text="Сохранить пресет", command=self.save_preset).pack(side="left", padx=(0, 6))
        ttk.Button(preset_bar, text="Загрузить пресет", command=self.load_preset).pack(side="left", padx=(0, 6))
        ttk.Button(preset_bar, text="Сброс настроек", command=self.reset_defaults).pack(side="left")

        queue_bar = ttk.Frame(f, style="Card.TFrame")
        queue_bar.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        ttk.Button(queue_bar, text="Добавить текущую задачу в очередь", command=self.add_current_to_queue).pack(side="left", padx=(0, 6))
        ttk.Button(queue_bar, text="Удалить выбранную", command=self.remove_selected_queue).pack(side="left", padx=(0, 6))
        ttk.Button(queue_bar, text="Очистить очередь", command=self.clear_queue).pack(side="left")

        self.queue_listbox = tk.Listbox(f, height=8, relief="flat", font=("Consolas", 9))
        self.queue_listbox.grid(row=2, column=0, sticky="nsew")

    def _place_columns(self):
        if self.layout_var.get() == "Превью слева":
            self.right_col.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
            self.left_col.grid(row=0, column=1, sticky="nsew")
        else:
            self.left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
            self.right_col.grid(row=0, column=1, sticky="nsew")

    def _apply_skin(self):
        sk = UI_SKINS.get(self.skin_var.get(), UI_SKINS["Мульт-Неон"])
        self.root.configure(bg=sk["bg"])

        st = ttk.Style()
        st.theme_use("clam")
        st.configure("TFrame", background=sk["bg"])
        st.configure("Card.TFrame", background=sk["card"])
        st.configure("TNotebook", background=sk["bg"], borderwidth=0)
        st.configure("TNotebook.Tab", background=sk["btn"], foreground=sk["text"], padding=[10, 6], font=("Comic Sans MS", 9, "bold"))
        st.map("TNotebook.Tab", background=[("selected", sk["accent"])], foreground=[("selected", "#ffffff")])

        st.configure("TLabel", background=sk["card"], foreground=sk["text"], font=("Comic Sans MS", 9))
        st.configure("Sub.TLabel", background=sk["card"], foreground=sk["text"], font=("Comic Sans MS", 9))
        st.configure("Muted.TLabel", background=sk["card"], foreground=sk["muted"], font=("Comic Sans MS", 9))
        st.configure("Head.TLabel", background=sk["card"], foreground=sk["title"], font=("Comic Sans MS", 10, "bold"))

        st.configure("TButton", background=sk["btn"], foreground=sk["text"], borderwidth=0, padding=6, font=("Comic Sans MS", 9, "bold"))
        st.map("TButton", background=[("active", sk["btn_act"])])

        st.configure("Cut.TButton", background=sk["accent"], foreground="#ffffff", borderwidth=0, padding=10, font=("Comic Sans MS", 11, "bold"))
        st.map("Cut.TButton", background=[("active", sk["btn_act"])])

        st.configure("TCheckbutton", background=sk["card"], foreground=sk["text"], font=("Comic Sans MS", 9))
        st.map("TCheckbutton", background=[("active", sk["card"])])

        if hasattr(self, "canvas"):
            self.canvas.configure(bg=sk["log_bg"], highlightbackground=sk["border"])
        if hasattr(self, "log_text"):
            self.log_text.configure(bg=sk["log_bg"], fg=sk["log_fg"], insertbackground=sk["accent"])
        if hasattr(self, "queue_listbox"):
            self.queue_listbox.configure(bg=sk["log_bg"], fg=sk["log_fg"], selectbackground=sk["accent"])

    def _log_startup_info(self):
        ff_state = "найден" if self.ff else "не найден"
        fp_state = "найден" if self.fp else "не найден"
        pil_state = "активен" if HAS_PIL else "нет Pillow"
        self.log(f"Запущено {APP_TITLE} v{APP_VERSION} | ffmpeg: {ff_state} | ffprobe: {fp_state} | превью: {pil_state}")

    def log(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{ts}] {msg}\n")
        self.log_text.see("end")

    def clear_log(self):
        self.log_text.delete("1.0", "end")

    def collect_config(self) -> StudioConfig:
        return StudioConfig(
            skin=self.skin_var.get(),
            layout=self.layout_var.get(),
            glare=self.glare_var.get(),
            glare_intensity=SystemTools.safe_int(self.glare_int_var.get(), 35, 5, 100),
            show_grid=self.grid_var.get(),
            show_badges=self.badges_var.get(),
            src_path=self.src_var.get().strip(),
            bg_dir=self.bg_dir_var.get().strip(),
            bg_file=self.bg_file_var.get().strip(),
            bg_mode=self.bg_mode_var.get(),
            banner_path=self.banner_var.get().strip(),
            out_dir=self.out_dir_var.get().strip() or os.path.join(os.path.expanduser("~"), "Desktop", "ToonCut_Clips"),
            prefix=self.prefix_var.get().strip() or "toon",
            scene=self.scene_var.get(),
            share=self.share_var.get(),
            clip_len=SystemTools.safe_int(self.len_var.get(), 30, 3, 600),
            clip_cnt=SystemTools.safe_int(self.cnt_var.get(), 5, 1, 200),
            start_offset=SystemTools.safe_float(self.offset_var.get(), 0.0, 0.0, 86400.0),
            text=self.txt_var.get(),
            font=self.font_var.get(),
            font_size=SystemTools.safe_int(self.font_sz_var.get(), 48, 16, 140),
            text_color=self.txt_col_var.get(),
            border_color=self.brd_col_var.get(),
            border_width=SystemTools.safe_int(self.brd_w_var.get(), 4, 0, 12),
            text_pos=self.txt_pos_var.get(),
            text_box=self.txt_box_var.get(),
            resolution=self.res_var.get(),
            fps=SystemTools.safe_int(self.fps_var.get(), 30, 15, 120),
            crf=SystemTools.safe_int(self.crf_var.get(), 21, 14, 32),
            preset=self.preset_var.get(),
            mirror_top=self.mirror_top_var.get(),
            mirror_bg=self.mirror_bg_var.get(),
            mute_bg=self.mute_bg_var.get(),
            bg_volume=SystemTools.safe_float(self.bg_vol_var.get(), 0.15, 0.0, 3.0),
            main_volume=SystemTools.safe_float(self.main_vol_var.get(), 1.0, 0.0, 3.0),
            sharpen_top=self.sharpen_top_var.get(),
            open_after=self.open_after_var.get(),
        )

    def apply_config(self, cfg: StudioConfig):
        self.skin_var.set(cfg.skin)
        self.layout_var.set(cfg.layout)
        self.glare_var.set(cfg.glare)
        self.glare_int_var.set(str(cfg.glare_intensity))
        self.grid_var.set(cfg.show_grid)
        self.badges_var.set(cfg.show_badges)
        self.src_var.set(cfg.src_path)
        self.bg_dir_var.set(cfg.bg_dir)
        self.bg_mode_var.set(cfg.bg_mode)
        self.bg_file_var.set(cfg.bg_file)
        self.banner_var.set(cfg.banner_path)
        self.out_dir_var.set(cfg.out_dir)
        self.prefix_var.set(cfg.prefix)
        self.scene_var.set(cfg.scene)
        self.share_var.set(cfg.share)
        self.len_var.set(str(cfg.clip_len))
        self.cnt_var.set(str(cfg.clip_cnt))
        self.offset_var.set(str(cfg.start_offset))
        self.txt_var.set(cfg.text)
        self.font_var.set(cfg.font)
        self.font_sz_var.set(str(cfg.font_size))
        self.txt_col_var.set(cfg.text_color)
        self.brd_col_var.set(cfg.border_color)
        self.brd_w_var.set(str(cfg.border_width))
        self.txt_pos_var.set(cfg.text_pos)
        self.txt_box_var.set(cfg.text_box)
        self.res_var.set(cfg.resolution)
        self.fps_var.set(str(cfg.fps))
        self.crf_var.set(str(cfg.crf))
        self.preset_var.set(cfg.preset)
        self.mirror_top_var.set(cfg.mirror_top)
        self.mirror_bg_var.set(cfg.mirror_bg)
        self.mute_bg_var.set(cfg.mute_bg)
        self.bg_vol_var.set(str(cfg.bg_volume))
        self.main_vol_var.set(str(cfg.main_volume))
        self.sharpen_top_var.set(cfg.sharpen_top)
        self.open_after_var.set(cfg.open_after)

        self._apply_skin()
        self._place_columns()
        self._refresh_bg_combo()
        self.refresh_source_preview()

    def reset_defaults(self):
        self.apply_config(StudioConfig())
        self.log("Настройки сброшены к значениям по умолчанию.")

    def save_preset(self):
        path = filedialog.asksaveasfilename(
            parent=self.root,
            defaultextension=".json",
            filetypes=[("JSON preset", "*.json")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(self.collect_config()), f, ensure_ascii=False, indent=2)
        self.log(f"Пресет сохранён: {os.path.basename(path)}")

    def load_preset(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=[("JSON preset", "*.json")])
        if not path or not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        valid_fields = {fld.name for fld in StudioConfig.__dataclass_fields__.values()}
        filtered = {k: v for k, v in raw.items() if k in valid_fields}
        self.apply_config(StudioConfig(**filtered))
        self.log(f"Пресет загружен: {os.path.basename(path)}")

    def add_current_to_queue(self):
        cfg = self.collect_config()
        self.job_queue.append(cfg)
        label = f"{len(self.job_queue)}. {os.path.basename(cfg.src_path) or 'Без файла'} | {cfg.clip_cnt}x{cfg.clip_len}с | {cfg.scene}"
        self.queue_listbox.insert("end", label)
        self.log(f"Задача добавлена в очередь (всего: {len(self.job_queue)}).")

    def remove_selected_queue(self):
        sel = self.queue_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        self.queue_listbox.delete(idx)
        if 0 <= idx < len(self.job_queue):
            self.job_queue.pop(idx)
            self.log("Задача удалена из очереди.")

    def clear_queue(self):
        self.job_queue.clear()
        self.queue_listbox.delete(0, "end")
        self.log("Очередь очищена.")

    def pick_video(self):
        path = filedialog.askopenfilename(
            parent=self.root,
            filetypes=[("Video files", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v"), ("All files", "*.*")],
        )
        if path:
            self.src_var.set(path)
            self.refresh_source_preview()

    def pick_bg_dir(self):
        folder = filedialog.askdirectory(parent=self.root)
        if folder:
            self.bg_dir_var.set(folder)
            self._refresh_bg_combo()

    def _refresh_bg_combo(self):
        files = self.bg_lib.scan(self.bg_dir_var.get())
        names = [os.path.basename(p) for p in files]
        self.bg_file_combo["values"] = names if names else [""]
        if names and self.bg_file_var.get() not in names:
            self.bg_file_var.set(names[0])
        elif not names:
            self.bg_file_var.set("")
        self.log(f"Библиотека фонов: найдено {len(files)} роликов.")

    def pick_banner(self):
        path = filedialog.askopenfilename(
            parent=self.root,
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp"), ("All files", "*.*")],
        )
        if path:
            self.banner_var.set(path)
            self.log(f"Выбран баннер: {os.path.basename(path)}")

    def pick_out_dir(self):
        folder = filedialog.askdirectory(parent=self.root)
        if folder:
            self.out_dir_var.set(folder)

    def open_output_folder(self):
        out_d = self.out_dir_var.get().strip()
        if out_d and os.path.isdir(out_d):
            try:
                os.startfile(out_d)
            except Exception as e:
                self.log(f"Не удалось открыть папку: {e}")
        else:
            self.log("Папка вывода ещё не создана.")

    def refresh_source_preview(self):
        src = self.src_var.get().strip()
        if not src:
            self.top_pil = None
            return

        def worker():
            out_jpg = os.path.join(self.tmp_dir, "preview_frame.jpg")
            ok = False
            if os.path.exists(src) and self.ff:
                ok = MediaProbe.grab_frame(src, out_jpg, self.ff, 2.0) or MediaProbe.grab_frame(src, out_jpg, self.ff, 0.0)
            elif src.startswith(("http://", "https://")):
                yt_id = MediaProbe.extract_youtube_id(src)
                if yt_id:
                    ok = MediaProbe.download_youtube_thumb(yt_id, out_jpg)

            if ok and HAS_PIL and os.path.exists(out_jpg):
                try:
                    im = Image.open(out_jpg).convert("RGB")
                    self.root.after(0, lambda img=im: setattr(self, "top_pil", img))
                    self.root.after(0, lambda: self.log("Кадр для верхнего окна обновлён."))
                except Exception as e:
                    self.root.after(0, lambda err=e: self.log(f"Ошибка чтения кадра: {err}"))
            else:
                self.root.after(0, lambda: self.log("Не удалось получить кадр по ссылке или файлу."))

        threading.Thread(target=worker, daemon=True).start()

    def _schedule_animation(self):
        self.phase += 0.08
        skin_cfg = UI_SKINS.get(self.skin_var.get(), UI_SKINS["Мульт-Неон"])
        text_hex = TEXT_COLORS.get(self.txt_col_var.get(), "#facc15")
        border_hex = BORDER_COLORS.get(self.brd_col_var.get(), "#000000")

        self.renderer.render(
            phase=self.phase,
            top_pil=self.top_pil,
            scene_name=self.scene_var.get(),
            share_str=self.share_var.get(),
            skin_cfg=skin_cfg,
            glare_enabled=self.glare_var.get(),
            glare_intensity=SystemTools.safe_int(self.glare_int_var.get(), 35, 5, 100),
            show_grid=self.grid_var.get(),
            show_badges=self.badges_var.get(),
            mirror_top=self.mirror_top_var.get(),
            mirror_bg=self.mirror_bg_var.get(),
            text_str=self.txt_var.get(),
            font_name=self.font_var.get(),
            font_size=SystemTools.safe_int(self.font_sz_var.get(), 48, 16, 140),
            text_hex=text_hex,
            border_hex=border_hex,
            text_pos=self.txt_pos_var.get(),
        )
        self.status_lbl.configure(text=f"{self.scene_var.get()} • {self.font_var.get()} • {self.txt_col_var.get()}")
        self.root.after(50, self._schedule_animation)

    def start_render(self):
        if self.running:
            self.log("Рендер уже выполняется.")
            return
        if not self.ff or not self.fp:
            messagebox.showerror("Нет FFmpeg", "Не найдены ffmpeg.exe / ffprobe.exe рядом со скриптом или в PATH.")
            return

        tasks = list(self.job_queue) if self.job_queue else [self.collect_config()]
        for item in tasks:
            if not item.src_path or not os.path.exists(item.src_path):
                messagebox.showwarning("Нужен видеофайл", "Укажи существующий локальный видеофайл кнопкой «Файл».")
                return

        self.running = True
        self.cut_btn.configure(state="disabled")
        threading.Thread(target=self._render_batch_worker, args=(tasks,), daemon=True).start()

    def _render_batch_worker(self, tasks: List[StudioConfig]):
        try:
            for t_idx, cfg in enumerate(tasks, 1):
                self.root.after(0, lambda i=t_idx, total=len(tasks): self.log(f"=== Задача {i}/{total} ==="))
                self._render_single_config(cfg)
        finally:
            self.root.after(0, self._on_render_finished)

    def _on_render_finished(self):
        self.running = False
        self.cut_btn.configure(state="normal")
        self.log("Все задачи завершены.")

    def _render_single_config(self, cfg: StudioConfig):
        os.makedirs(cfg.out_dir, exist_ok=True)
        duration = MediaProbe.probe_duration(cfg.src_path, self.fp)
        if duration <= 0:
            self.root.after(0, lambda: self.log("Ошибка: не удалось определить длительность входного видео."))
            return

        starts = ClipTimelinePlanner.compute_starts(duration, cfg.clip_len, cfg.clip_cnt, cfg.start_offset)
        share_map = {
            "25%": 0.25,
            "35%": 0.35,
            "45%": 0.45,
            "50%": 0.50,
            "60%": 0.60,
            "70%": 0.70,
        }
        bot_ratio = share_map.get(cfg.share, 0.50)
        out_w, out_h = RESOLUTIONS.get(cfg.resolution, (1080, 1920))
        bot_h = int(out_h * bot_ratio)
        bot_h -= bot_h % 2
        top_h = out_h - bot_h

        self.bg_lib.scan(cfg.bg_dir)
        fallback_hex = BG_SCENES.get(cfg.scene, ("#120d28",))[0]
        text_hex = TEXT_COLORS.get(cfg.text_color, "#facc15")
        border_hex = BORDER_COLORS.get(cfg.border_color, "#000000")

        for idx, st_sec in enumerate(starts, 1):
            out_name = f"{cfg.prefix}_{idx:02d}.mp4"
            out_file = os.path.join(cfg.out_dir, out_name)
            bg_video = None if cfg.bg_mode == "Встроенная сцена" else self.bg_lib.pick_file(cfg.bg_mode, cfg.bg_file)

            self.root.after(
                0,
                lambda i=idx, n=len(starts), s=st_sec, fn=out_name: self.log(
                    f"Сборка {i}/{n}: {fn} (старт {SystemTools.format_seconds(s)})..."
                ),
            )

            cmd = RenderCommandBuilder.build(
                ff_bin=self.ff,
                src_path=cfg.src_path,
                out_file=out_file,
                start_sec=st_sec,
                clip_len=cfg.clip_len,
                out_w=out_w,
                out_h=out_h,
                top_h=top_h,
                bot_h=bot_h,
                fps=cfg.fps,
                crf=cfg.crf,
                preset=cfg.preset,
                bg_video=bg_video,
                fallback_hex=fallback_hex,
                banner_path=cfg.banner_path,
                text_raw=cfg.text,
                font_name=cfg.font,
                font_size=cfg.font_size,
                text_hex=text_hex,
                border_hex=border_hex,
                border_w=cfg.border_width,
                text_pos=cfg.text_pos,
                text_box=cfg.text_box,
                mirror_top=cfg.mirror_top,
                mirror_bg=cfg.mirror_bg,
                sharpen_top=cfg.sharpen_top,
                mute_bg=cfg.mute_bg,
                bg_vol=cfg.bg_volume,
                main_vol=cfg.main_volume,
            )

            res = SystemTools.run_hidden(cmd, text=True)
            if res.returncode == 0 and os.path.exists(out_file) and os.path.getsize(out_file) > 1024:
                self.root.after(0, lambda fn=out_name: self.log(f"Готово: {fn}"))
            else:
                lines = [ln.strip() for ln in (res.stderr or "").splitlines() if ln.strip()]
                err_msg = lines[-1] if lines else "Ошибка FFmpeg"
                self.root.after(0, lambda e=err_msg: self.log(f"Ошибка: {e}"))

        self.root.after(0, lambda d=cfg.out_dir: self.log(f"Папка результата: {d}"))
        if cfg.open_after:
            try:
                os.startfile(cfg.out_dir)
            except Exception:
                pass


def main():
    root = tk.Tk()
    ToonClipperMegaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
