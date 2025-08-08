# dicom_viewer.py
# Улучшенный DICOM Просмотрщик: естественное отображение, ползунки, загрузка файлов
# Установка: pip install pydicom pillow numpy

import os
import tkinter as tk
from tkinter import filedialog, Label, Button, Frame, Scale, VERTICAL, Text
import pydicom
import numpy as np
from PIL import Image, ImageTk

class DICOMViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("📄 DICOM Просмотрщик — ЗАО МЦК")
        self.root.geometry("1300x800")

        logo_path = "logo.ico"
        if os.path.exists(logo_path):
            try:
                self.root.iconbitmap(logo_path)
            except Exception as e:
                print("Ошибка загрузки иконки:", e)
        else:
            print(f"⚠️ Файл 'logo.ico' не найден. Положите его в папку: {os.getcwd()}")

        self.filepaths = []
        self.current_index = 0
        self.is_playing = False
        self.play_interval = 800

        # Начальные значения для естественного вида
        self.default_center = 100
        self.default_width = 800

        self.setup_ui()
        self.bind_keys()

    def setup_ui(self):
        """Создание интерфейса: левая колонка с управлением"""
        # Основной контейнер
        main_frame = Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 🔵 ЛЕВАЯ КОЛОНКА (управление)
        left_panel = Frame(main_frame, width=320, bg="#f0f0f0", relief=tk.SUNKEN, bd=1)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        left_panel.pack_propagate(False)

        # --- 1. Кнопки ---
        btn_frame = Frame(left_panel, bg="#f0f0f0")
        btn_frame.pack(fill=tk.X, pady=10, padx=10)

        Button(btn_frame, text="📂 Открыть папку", command=self.load_folder, bg="#4CAF50", fg="white", width=18).pack(fill=tk.X, pady=2)
        Button(btn_frame, text="📄 Открыть файл", command=self.load_file, bg="#4CAF50", fg="white", width=18).pack(fill=tk.X, pady=2)
        Button(btn_frame, text="⬅️ Назад", command=self.prev_image, width=18).pack(fill=tk.X, pady=2)
        Button(btn_frame, text="➡️ Вперёд", command=self.next_image, width=18).pack(fill=tk.X, pady=2)

        # --- 2. Ползунки Яркость/Контраст ---
        slider_container = Frame(left_panel, bg="#f0f0f0")
        slider_container.pack(fill=tk.X, pady=15, padx=10)

        # Яркость
        bright_frame = Frame(slider_container, bg="#f0f0f0")
        bright_frame.pack(side=tk.LEFT, expand=True)
        Label(bright_frame, text="Яркость", bg="#f0f0f0").pack()
        self.scale_center = Scale(bright_frame, from_=300, to=0, orient=VERTICAL, length=200,
                                  command=self.update_image, showvalue=False)
        self.scale_center.set(100)  # Естественное значение
        self.scale_center.pack()

        # Контраст
        contrast_frame = Frame(slider_container, bg="#f0f0f0")
        contrast_frame.pack(side=tk.LEFT, expand=True)
        Label(contrast_frame, text="Контраст", bg="#f0f0f0").pack()
        self.scale_width = Scale(contrast_frame, from_=800, to=0, orient=VERTICAL, length=200,
                                 command=self.update_image, showvalue=False)
        self.scale_width.set(800)  # Широкое окно → низкий контраст
        self.scale_width.pack()

        # --- 3. Метаданные ---
        meta_frame = Frame(left_panel, bg="#f0f0f0")
        meta_frame.pack(fill=tk.X, pady=10, padx=10)
        Label(meta_frame, text="Метаданные", bg="#f0f0f0", font=("Arial", 10, "bold")).pack()
        self.metadata_text = Text(meta_frame, wrap=tk.WORD, height=8, width=36, font=("Courier", 9))
        self.metadata_text.pack(pady=5)

        logo_frame = Frame(left_panel, bg="#f0f0f0")
        logo_frame.pack(side=tk.BOTTOM, pady=10)

# Загрузка изображения (должно быть в той же папке, что и скрипт)
        logo_path = "logo.png"  # Укажи путь к твоему файлу
        if os.path.exists(logo_path):
            logo_pil = Image.open(logo_path).resize((300, 100), Image.Resampling.LANCZOS)  # Уменьшаем
            logo_tk = ImageTk.PhotoImage(logo_pil)
            logo_label = Label(logo_frame, image=logo_tk, bg="#f0f0f0")
            logo_label.image = logo_tk  # Обязательно сохранить ссылку!
            logo_label.pack()
        else:
            Label(logo_frame, text="Логотип", bg="#f0f0f0").pack()  # Резервная надпись
        # Статус
        self.status_label = Label(left_panel, text="Готово", bd=1, relief=tk.SUNKEN, anchor=tk.W, bg="#e0e0e0")
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)

        # 🔴 ПРАВАЯ ЧАСТЬ — ОКНО ИЗОБРАЖЕНИЯ
        right_frame = Frame(main_frame, bg="black")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(0, 0), pady=5)

        self.image_label = Label(right_frame, bg="black")
        self.image_label.pack(expand=True, fill=tk.BOTH)

    def bind_keys(self):
        """Горячие клавиши"""
        self.root.bind("<Left>", lambda e: self.prev_image())
        self.root.bind("<Right>", lambda e: self.next_image())
        self.root.bind("<space>", lambda e: self.toggle_play())
        self.root.bind("<MouseWheel>", self.on_mousewheel)
        self.root.focus_set()

    def on_mousewheel(self, event):
        if event.delta > 0:
            self.prev_image()
        else:
            self.next_image()

    def load_folder(self):
        folder = filedialog.askdirectory(title="Выберите папку с DICOM-файлами")
        if not folder:
            return
        slices = []
        for root, _, files in os.walk(folder):
            for f in files:
                if f.lower().endswith('.dcm') or '.' not in f:
                    filepath = os.path.join(root, f)
                    try:
                        ds = pydicom.dcmread(filepath, stop_before_pixels=True)
                        slices.append((ds, filepath))
                    except Exception:
                        continue
        if not slices:
            self.status_label.config(text="❌ Нет DICOM-файлов")
            return
        try:
            slices.sort(key=lambda x: int(x[0].InstanceNumber))
        except:
            slices.sort(key=lambda x: x[1])
        self.filepaths = [fp for _, fp in slices]
        self.current_index = 0
        self.status_label.config(text=f"✅ Загружено {len(self.filepaths)} файлов")
        self.update_image()

    def load_file(self):
        """Загрузка одного или нескольких DICOM-файлов"""
        files = filedialog.askopenfilenames(
            title="Выберите DICOM-файл(ы)",
            filetypes=[("DICOM files", "*.dcm"), ("Все файлы", "*.*")]
        )
        if not files:
            return
        self.filepaths = list(files)
        self.current_index = 0
        self.status_label.config(text=f"✅ Загружено {len(self.filepaths)} файлов")
        self.update_image()

    def update_image(self, val=None):
        """Отображение с естественной нормализацией по умолчанию"""
        if not self.filepaths:
            return
        filepath = self.filepaths[self.current_index]
        try:
            ds = pydicom.dcmread(filepath)
            pixels = ds.pixel_array.astype(float)

            # Получаем значения из ползунков
            center = self.scale_center.get()
            width = self.scale_width.get()

            # 🔹 ЕСТЕСТВЕННАЯ НОРМАЛИЗАЦИЯ (как в matplotlib)
            min_val = float(pixels.min())
            max_val = float(pixels.max())

            # Если ползунки в "нейтральном" положении — показываем весь диапазон
            if width >= 700 and 80 <= center <= 120:
                # Полная шкала серого
                if max_val > min_val:
                    pixels = (pixels - min_val) / (max_val - min_val) * 255
                else:
                    pixels = np.zeros_like(pixels)
            else:
                # Обычное оконирование
                low = center - width / 2
                high = center + width / 2
                pixels = np.clip(pixels, low, high)
                pixels = (pixels - low) / (high - low) * 255

            pixels = pixels.astype(np.uint8)

            # Конвертация
            img_pil = Image.fromarray(pixels)
            img_tk = ImageTk.PhotoImage(img_pil)
            self.image_label.config(image=img_tk)
            self.image_label.image = img_tk  # Сохраняем ссылку

            # Метаданные
            self.metadata_text.delete(1.0, tk.END)
            meta = (
                f"Файл: {os.path.basename(filepath)[:30]}\n"
                f"Слайд: {self.current_index + 1}/{len(self.filepaths)}\n"
                f"Пациент: {getattr(ds, 'PatientName', '—')}\n"
                f"Модальность: {getattr(ds, 'Modality', '—')}\n"
                f"Window: {center}±{width//2}"
            )
            self.metadata_text.insert(tk.END, meta)

            self.status_label.config(text=f"Слайд {self.current_index + 1}/{len(self.filepaths)}")

        except Exception as e:
            self.status_label.config(text=f"❌ Ошибка: {str(e)}")

    def next_image(self):
        if self.filepaths:
            self.current_index = (self.current_index + 1) % len(self.filepaths)
            self.update_image()

    def prev_image(self):
        if self.filepaths:
            self.current_index = (self.current_index - 1) % len(self.filepaths)
            self.update_image()

    def toggle_play(self):
        self.is_playing = not self.is_playing
        btns = [w for w in self.root.winfo_children()[0].winfo_children()[0].winfo_children() if "Авт" in w.cget("text")]
        if btns:
            btns[0].config(text="⏸️ Стоп" if self.is_playing else "⏯️ Авто")
        if self.is_playing:
            self.auto_play_next()

    def auto_play_next(self):
        if self.is_playing:
            self.next_image()
            self.root.after(self.play_interval, self.auto_play_next)


# === Запуск приложения ===
if __name__ == "__main__":
    root = tk.Tk()
    app = DICOMViewer(root)
    root.mainloop()