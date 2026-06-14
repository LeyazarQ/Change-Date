import os
import sys
import subprocess
from PIL import Image, ImageDraw, ImageFont
import shutil

import customtkinter as ctk
from tkinter import messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD

# ------------------------------------------------------------------
# Логика обработки
# ------------------------------------------------------------------
INPUT_FOLDER = "input"
OUTPUT_FOLDER = "output"
SUPPORTED = (".jpg", ".jpeg", ".png")


def find_font(size):
    candidates = [
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def process_images(dates, font_size, crop_size, log):
    os.makedirs(INPUT_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    files = sorted(
        f for f in os.listdir(INPUT_FOLDER) if f.lower().endswith(SUPPORTED)
    )
    if not files:
        log("В папке input нет фотографий.")
        return 0

    if not dates:
        log("Не введены даты.")
        return 0

    font = find_font(font_size)
    margin = max(int(font_size * 0.25), 4)
    exported = 0

    for i, file in enumerate(files):
        if i >= len(dates):
            break
        try:
            img = Image.open(os.path.join(INPUT_FOLDER, file)).convert("RGB")
            w, h = img.size

            crop = min(crop_size, h - 1)
            if crop > 0:
                img = img.crop((0, 0, w, h - crop))
            w, h = img.size

            draw = ImageDraw.Draw(img)
            text = dates[i]
            bbox = draw.textbbox((0, 0), text, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

            x = w - tw - margin
            y = h - th - margin
            draw.text((x + 2, y + 2), text, fill="black", font=font)
            draw.text((x, y), text, fill="white", font=font)

            img.save(os.path.join(OUTPUT_FOLDER, file))
            exported += 1
            log(f"✓ {file} → {text}")
        except Exception as e:
            log(f"✗ {file}: {e}")

    log(f"Готово. Экспортировано: {exported}")
    return exported


def open_folder(path):
    os.makedirs(path, exist_ok=True)
    abspath = os.path.abspath(path)
    if sys.platform == "win32":
        os.startfile(abspath)
    elif sys.platform == "darwin":
        subprocess.run(["open", abspath])
    else:
        subprocess.run(["xdg-open", abspath])


# ------------------------------------------------------------------
# Интерфейс
# ------------------------------------------------------------------
class App(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Dates by Leyazar")
        self.geometry("1200x800")
        self.minsize(820, 560)

        os.makedirs(INPUT_FOLDER, exist_ok=True)
        os.makedirs(OUTPUT_FOLDER, exist_ok=True)

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_settings()
        self._build_main()
        self._build_bottom()

        self.refresh_count()

    # ----- левая панель настроек -----
    def _build_settings(self):
        panel = ctk.CTkFrame(self, width=280, corner_radius=14)
        panel.grid(row=0, column=0, padx=(16, 8), pady=16, sticky="nsw")
        panel.grid_propagate(False)

        ctk.CTkLabel(
            panel, text="Настройки",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(18, 12))

        ctk.CTkLabel(panel, text="Размер шрифта").pack(anchor="w", padx=20)
        self.font_size = ctk.CTkSlider(panel, from_=10, to=200, number_of_steps=190,
                                       command=self._update_font_label)
        self.font_size.set(40)
        self.font_size.pack(fill="x", padx=20, pady=(2, 0))
        self.font_label = ctk.CTkLabel(panel, text="40 px")
        self.font_label.pack(anchor="e", padx=20, pady=(0, 10))

        ctk.CTkLabel(panel, text="Обрезка снизу").pack(anchor="w", padx=20)
        self.crop = ctk.CTkSlider(panel, from_=0, to=800, number_of_steps=800,
                                  command=self._update_crop_label)
        self.crop.set(100)
        self.crop.pack(fill="x", padx=20, pady=(2, 0))
        self.crop_label = ctk.CTkLabel(panel, text="100 px")
        self.crop_label.pack(anchor="e", padx=20, pady=(0, 16))

        ctk.CTkLabel(panel, text="Даты (через запятую)").pack(anchor="w", padx=20)
        self.dates_box = ctk.CTkTextbox(panel, height=180)
        self.dates_box.pack(fill="x", padx=20, pady=(2, 12))

    def _update_font_label(self, v):
        self.font_label.configure(text=f"{int(float(v))} px")

    def _update_crop_label(self, v):
        self.crop_label.configure(text=f"{int(float(v))} px")

    # ----- центральная зона (drag&drop + лог) -----
    def _build_main(self):
        main = ctk.CTkFrame(self, corner_radius=14)
        main.grid(row=0, column=1, padx=(8, 16), pady=16, sticky="nsew")
        main.grid_rowconfigure(0, weight=2)
        main.grid_rowconfigure(1, weight=3)
        main.grid_columnconfigure(0, weight=1)

        self.drop = ctk.CTkFrame(main, corner_radius=12,
                                 fg_color=("gray85", "gray20"),
                                 border_width=2, border_color=("gray60", "gray40"))
        self.drop.grid(row=0, column=0, padx=14, pady=(14, 8), sticky="nsew")
        self.drop.grid_propagate(False)

        ctk.CTkLabel(
            self.drop, text="⬇  Перетащи фото сюда",
            font=ctk.CTkFont(size=22, weight="bold")
        ).place(relx=0.5, rely=0.42, anchor="center")

        self.count_label = ctk.CTkLabel(
            self.drop, text="В папке input: 0 фото",
            font=ctk.CTkFont(size=14)
        )
        self.count_label.place(relx=0.98, rely=0.06, anchor="ne")

        self.drop.drop_target_register(DND_FILES)
        self.drop.dnd_bind("<<Drop>>", self.on_drop)

        self.log_box = ctk.CTkTextbox(main, corner_radius=12)
        self.log_box.grid(row=1, column=0, padx=14, pady=(8, 14), sticky="nsew")
        self.log_box.configure(state="disabled")

    # ----- нижняя панель кнопок -----
    def _build_bottom(self):
        bar = ctk.CTkFrame(self, height=64, corner_radius=14)
        bar.grid(row=1, column=0, columnspan=2, padx=16, pady=(0, 16), sticky="ew")

        ctk.CTkButton(bar, text="📂 Открыть input", width=150,
                      command=lambda: open_folder(INPUT_FOLDER)).pack(
            side="left", padx=12, pady=12)
        ctk.CTkButton(bar, text="📂 Открыть output", width=150,
                      command=lambda: open_folder(OUTPUT_FOLDER)).pack(
            side="left", padx=4, pady=12)
        ctk.CTkButton(bar, text="🔄 Обновить", width=110,
                      command=self.refresh_count).pack(side="left", padx=4)
        ctk.CTkButton(bar, text="📤 Копировать output", width=170,
                      command=self.copy_output).pack(side="left", padx=4)

        ctk.CTkButton(bar, text="🗑 Очистить папки", width=110,
                      fg_color="#a83232", hover_color="#822626",
                      command=self.clear_folders).pack(side="left", padx=4)

        ctk.CTkButton(bar, text="▶  Экспорт", width=180,
                      font=ctk.CTkFont(size=15, weight="bold"),
                      fg_color="#2e8b57", hover_color="#256d44",
                      command=self.run).pack(side="right", padx=12, pady=12)

    # ----- действия -----
    def copy_output(self):
        dialog = ctk.CTkInputDialog(
            title="Копировать output",
            text="Введи путь, куда скопировать папку output:")
        dest = dialog.get_input()
        if not dest:
            return
        dest = dest.strip().strip('"')
        if not os.path.isdir(dest):
            self.log(f"✗ Путь не найден: {dest}")
            return
        target = os.path.join(dest, "output")
        try:
            shutil.copytree(OUTPUT_FOLDER, target, dirs_exist_ok=True)
            self.log(f"Папка output скопирована в: {target}")
        except Exception as e:
            self.log(f"✗ Ошибка копирования: {e}")


    def log(self, msg):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")
        self.update_idletasks()

    def count_input(self):
        return len([f for f in os.listdir(INPUT_FOLDER)
                    if f.lower().endswith(SUPPORTED)])

    def refresh_count(self):
        self.count_label.configure(text=f"В папке input: {self.count_input()} фото")

    def clear_folders(self):
        if not messagebox.askyesno("Очистка",
                                   "Удалить все фото из input и output?"):
            return
        deleted = 0
        for folder in (INPUT_FOLDER, OUTPUT_FOLDER):
            for f in os.listdir(folder):
                if f.lower().endswith(SUPPORTED):
                    try:
                        os.remove(os.path.join(folder, f))
                        deleted += 1
                    except Exception as e:
                        self.log(f"✗ {f}: {e}")
        self.refresh_count()
        self.log(f"Очищено. Удалено файлов: {deleted}")

    def on_drop(self, event):
        paths = self.tk.splitlist(event.data)
        copied = 0
        for p in paths:
            if os.path.isfile(p) and p.lower().endswith(SUPPORTED):
                try:
                    Image.open(p).convert("RGB").save(
                        os.path.join(INPUT_FOLDER, os.path.basename(p)))
                    copied += 1
                except Exception as e:
                    self.log(f"✗ {os.path.basename(p)}: {e}")
        self.refresh_count()
        if copied:
            self.log(f"Добавлено в input: {copied} фото")

    def run(self):
        dates = [d.strip() for d in
                 self.dates_box.get("1.0", "end").replace("\n", ",").split(",")
                 if d.strip()]
        font_size = int(self.font_size.get())
        crop_size = int(self.crop.get())

        if not dates:
            messagebox.showwarning("Нет дат", "Введи хотя бы одну дату.")
            return

        self.log("─" * 30)
        exported = process_images(dates, font_size, crop_size, self.log)
        self.count_label.configure(
            text=f"В input: {self.count_input()} | Экспортировано: {exported}")


if __name__ == "__main__":
    App().mainloop()