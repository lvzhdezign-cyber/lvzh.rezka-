import os
import sys
import glob
import random
import shutil
import threading
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import numpy as np


def get_ffmpeg_paths():
    """Ищет ffmpeg и ffprobe рядом с exe или в системе."""
    base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    local_ffmpeg = os.path.join(base_dir, "ffmpeg.exe")
    local_ffprobe = os.path.join(base_dir, "ffprobe.exe")

    ffmpeg_bin = local_ffmpeg if os.path.exists(local_ffmpeg) else shutil.which("ffmpeg")
    ffprobe_bin = local_ffprobe if os.path.exists(local_ffprobe) else shutil.which("ffprobe")
    return ffmpeg_bin, ffprobe_bin


def get_duration(video_path, ffprobe_bin):
    cmd = [
        ffprobe_bin, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return float(res.stdout.strip())


def find_top_moments(video_path, ffmpeg_bin, ffprobe_bin, clip_len=30, top_n=3):
    """Находит самые громкие и динамичные отрезки видео без платных API."""
    total_dur = get_duration(video_path, ffprobe_bin)
    if total_dur <= clip_len:
        return [0.0]

    # Извлекаем моно аудио 8kHz для быстрого анализа громкости
    cmd = [
        ffmpeg_bin, "-i", video_path,
        "-vn", "-ac", "1", "-ar", "8000",
        "-f", "s16le", "-"
    ]
    proc = subprocess.run(cmd, capture_output=True)
    audio = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32)

    sr = 8000
    samples_per_sec = sr
    total_secs = int(len(audio) // samples_per_sec)
    if total_secs <= clip_len:
        return [0.0]

    # Энергия каждой секунды
    sec_energy = np.array([
        np.mean(np.abs(audio[i * samples_per_sec:(i + 1) * samples_per_sec]))
        for i in range(total_secs)
    ])

    # Скользящее окно длиной clip_len
    window_scores = []
    for start in range(0, total_secs - clip_len):
        score = float(np.mean(sec_energy[start:start + clip_len]))
        window_scores.append((score, start))

    window_scores.sort(reverse=True, key=lambda x: x[0])

    selected = []
    for score, start in window_scores:
        # Не берём пересекающиеся куски
        if all(abs(start - s) >= clip_len for s in selected):
            selected.append(float(start))
        if len(selected) >= top_n:
            break

    selected.sort()
    return selected if selected else [0.0]


class AutoClipperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoShorts Clipper — Нарезка 9:16 с баннерами")
        self.root.geometry("620x470")
        self.root.resizable(False, False)

        self.video_path = tk.StringVar()
        self.bg_folder = tk.StringVar()
        self.banner_path = tk.StringVar()
        self.out_folder = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Desktop", "Clips_Output"))
        self.clip_len = tk.IntVar(value=30)
        self.clip_count = tk.IntVar(value=3)
        self.banner_pos = tk.StringVar(value="center")

        self.build_ui()

    def build_ui(self):
        pad = {"padx": 12, "pady": 6}

        tk.Label(self.root, text="1. Исходное видео (длинное):").grid(row=0, column=0, sticky="w", **pad)
        tk.Entry(self.root, textvariable=self.video_path, width=48).grid(row=0, column=1, **pad)
        tk.Button(self.root, text="Выбрать", command=self.pick_video).grid(row=0, column=2, **pad)

        tk.Label(self.root, text="2. Папка с нижним фоном (.mp4):").grid(row=1, column=0, sticky="w", **pad)
        tk.Entry(self.root, textvariable=self.bg_folder, width=48).grid(row=1, column=1, **pad)
        tk.Button(self.root, text="Папка", command=self.pick_bg_folder).grid(row=1, column=2, **pad)

        tk.Label(self.root, text="3. Баннер (.png, опционально):").grid(row=2, column=0, sticky="w", **pad)
        tk.Entry(self.root, textvariable=self.banner_path, width=48).grid(row=2, column=1, **pad)
        tk.Button(self.root, text="Выбрать", command=self.pick_banner).grid(row=2, column=2, **pad)

        tk.Label(self.root, text="4. Куда сохранять готовые клипы:").grid(row=3, column=0, sticky="w", **pad)
        tk.Entry(self.root, textvariable=self.out_folder, width=48).grid(row=3, column=1, **pad)
        tk.Button(self.root, text="Папка", command=self.pick_out_folder).grid(row=3, column=2, **pad)

        settings_frame = tk.Frame(self.root)
        settings_frame.grid(row=4, column=0, columnspan=3, sticky="w", padx=12, pady=8)

        tk.Label(settings_frame, text="Длина клипа (сек):").pack(side="left")
        tk.Spinbox(settings_frame, from_=10, to=90, textvariable=self.clip_len, width=5).pack(side="left", padx=(4, 15))

        tk.Label(settings_frame, text="Кол-во клипов:").pack(side="left")
        tk.Spinbox(settings_frame, from_=1, to=20, textvariable=self.clip_count, width=5).pack(side="left", padx=(4, 15))

        tk.Label(settings_frame, text="Позиция баннера:").pack(side="left")
        ttk.Combobox(
            settings_frame,
            textvariable=self.banner_pos,
            values=["center", "top", "bottom"],
            state="readonly",
            width=8
        ).pack(side="left", padx=4)

        self.start_btn = tk.Button(
            self.root,
            text="НАРЕЗАТЬ РОЛИКИ",
            bg="#2ecc71",
            fg="white",
            font=("Arial", 11, "bold"),
            height=2,
            command=self.start_processing
        )
        self.start_btn.grid(row=5, column=0, columnspan=3, sticky="ew", padx=12, pady=10)

        self.log_box = tk.Text(self.root, height=11, width=74, state="disabled", bg="#1e1e1e", fg="#d4d4d4")
        self.log_box.grid(row=6, column=0, columnspan=3, padx=12, pady=6)

    def log(self, text):
        self.log_box.config(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")

    def pick_video(self):
        p = filedialog.askopenfilename(filetypes=[("Video files", "*.mp4 *.mov *.mkv *.avi")])
        if p:
            self.video_path.set(p)

    def pick_bg_folder(self):
        p = filedialog.askdirectory()
        if p:
            self.bg_folder.set(p)

    def pick_banner(self):
        p = filedialog.askopenfilename(filetypes=[("Image files", "*.png *.jpg *.jpeg *.webp")])
        if p:
            self.banner_path.set(p)

    def pick_out_folder(self):
        p = filedialog.askdirectory()
        if p:
            self.out_folder.set(p)

    def start_processing(self):
        if not self.video_path.get() or not os.path.exists(self.video_path.get()):
            messagebox.showerror("Ошибка", "Выбери исходное видео!")
            return
        if not self.bg_folder.get() or not os.path.isdir(self.bg_folder.get()):
            messagebox.showerror("Ошибка", "Выбери папку с нижними фоновыми видео!")
            return

        bg_videos = glob.glob(os.path.join(self.bg_folder.get(), "*.mp4")) + \
                    glob.glob(os.path.join(self.bg_folder.get(), "*.mov"))
        if not bg_videos:
            messagebox.showerror("Ошибка", "В папке фонов нет .mp4 или .mov файлов!")
            return

        self.start_btn.config(state="disabled")
        threading.Thread(target=self.run_pipeline, args=(bg_videos,), daemon=True).start()

    def run_pipeline(self, bg_videos):
        try:
            ffmpeg_bin, ffprobe_bin = get_ffmpeg_paths()
            if not ffmpeg_bin or not ffprobe_bin:
                self.log("[ОШИБКА] Не найден ffmpeg.exe / ffprobe.exe!")
                return

            os.makedirs(self.out_folder.get(), exist_ok=True)
            src = self.video_path.get()
            clip_len = self.clip_len.get()
            top_n = self.clip_count.get()
            banner = self.banner_path.get().strip()

            self.log("Анализирую аудиодорожку и ищу лучшие моменты...")
            moments = find_top_moments(src, ffmpeg_bin, ffprobe_bin, clip_len=clip_len, top_n=top_n)
            self.log(f"Найдено моментов: {len(moments)} -> старт (сек): {[int(m) for m in moments]}")

            for idx, start_sec in enumerate(moments, 1):
                bg = random.choice(bg_videos)
                bg_dur = get_duration(bg, ffprobe_bin)
                bg_start = random.uniform(0, max(0.0, bg_dur - clip_len - 1))

                out_file = os.path.join(self.out_folder.get(), f"short_{idx:02d}.mp4")
                self.log(f"[{idx}/{len(moments)}] Собираю {os.path.basename(out_file)} (фон: {os.path.basename(bg)})...")

                # Верх 1080x960 + Низ 1080x960 = 1080x1920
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

                if banner and os.path.exists(banner):
                    cmd.extend(["-i", banner])
                    pos = self.banner_pos.get()
                    if pos == "top":
                        y_expr = "120"
                    elif pos == "bottom":
                        y_expr = "H-h-180"
                    else:
                        y_expr = "(H-h)/2"

                    filter_complex += (
                        f";[2:v]scale=720:-1[bnr];"
                        f"[base][bnr]overlay=(W-w)/2:{y_expr}[outv]"
                    )
                    map_v = "[outv]"
                else:
                    map_v = "[base]"

                cmd.extend([
                    "-filter_complex", filter_complex,
                    "-map", map_v,
                    "-map", "0:a?",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                    "-c:a", "aac", "-b:a", "128k",
                    "-shortest",
                    out_file
                ])

                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            self.log("ГОТОВО! Все клипы сохранены в папку вывода.")
            messagebox.showinfo("Готово", f"Нарезка завершена!\nФайлы тут:\n{self.out_folder.get()}")
        except Exception as e:
            self.log(f"[ОШИБКА] {e}")
        finally:
            self.start_btn.config(state="normal")


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoClipperApp(root)
    root.mainloop()
