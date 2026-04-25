"""
card_dialog.py – диалог создания / редактирования карточки с поддержкой медиа.

Использование:
    dlg = CardDialog(parent, db, deck_id, card_data=None)
    # card_data = tuple из get_cards_by_deck() или None для новой карточки
    dlg.wait()          # блокирует до закрытия
    if dlg.saved:
        ...             # данные уже записаны в БД
"""

import shutil
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

from theme import ThemeManager

# Поддерживаемые форматы
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a"}

PREVIEW_SIZE = (260, 160)  # максимальный размер превью изображения


def _copy_media(src_path: str | None, media_dir: Path) -> str | None:
    """Копирует файл в папку media и возвращает имя файла (не полный путь)."""
    if not src_path:
        return None
    src = Path(src_path)
    if not src.exists():
        return None
    dst = media_dir / src.name
    # Если файл с таким именем уже там — не копируем повторно
    if dst.resolve() == src.resolve():
        return src.name
    # Если имя занято — добавляем суффикс
    counter = 1
    while dst.exists():
        dst = media_dir / f"{src.stem}_{counter}{src.suffix}"
        counter += 1
    shutil.copy2(src, dst)
    return dst.name


class _MediaPicker(ttk.LabelFrame):
    """Виджет выбора одного медиафайла (изображение или аудио)."""

    def __init__(self, parent, label: str, kind: str, media_dir: Path, initial: str | None = None):
        super().__init__(parent, text=label, padding=8)
        self.kind = kind           # "image" | "audio"
        self.media_dir = media_dir
        self._filename: str | None = initial   # имя файла в media_dir (или None)
        self._photo = None         # держим ссылку, чтоб GC не убрал

        # Превью / статус
        self._preview_label = ttk.Label(self, text="Нет файла", style="Muted.TLabel",
                                        wraplength=260, justify="center")
        self._preview_label.pack(fill="x", pady=(0, 6))

        btn_row = ttk.Frame(self)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Выбрать…", command=self._pick).pack(side="left", padx=(0, 4))
        self._clear_btn = ttk.Button(btn_row, text="✕ Убрать", command=self._clear)
        self._clear_btn.pack(side="left")

        self._refresh_preview()

    # ── публичный интерфейс ──────────────────────────────────────────────────

    @property
    def filename(self) -> str | None:
        return self._filename

    # ── внутренние методы ────────────────────────────────────────────────────

    def _pick(self):
        if self.kind == "image":
            ftypes = [("Изображения", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                      ("Все файлы", "*.*")]
        else:
            ftypes = [("Аудио", "*.mp3 *.wav *.ogg *.flac *.aac *.m4a"),
                      ("Все файлы", "*.*")]

        path = filedialog.askopenfilename(title=f"Выбрать {'изображение' if self.kind=='image' else 'аудио'}",
                                          filetypes=ftypes)
        if path:
            name = _copy_media(path, self.media_dir)
            if name:
                self._filename = name
                self._refresh_preview()

    def _clear(self):
        self._filename = None
        self._photo = None
        self._refresh_preview()

    def _refresh_preview(self):
        if not self._filename:
            self._preview_label.config(image="", text="Нет файла")
            return

        full = self.media_dir / self._filename
        if not full.exists():
            self._preview_label.config(image="", text=f"⚠ Файл не найден:\n{self._filename}")
            return

        if self.kind == "image":
            try:
                img = Image.open(full)
                img.thumbnail(PREVIEW_SIZE, Image.LANCZOS)
                self._photo = ImageTk.PhotoImage(img)
                self._preview_label.config(image=self._photo, text="")
            except Exception as e:
                self._preview_label.config(image="", text=f"Ошибка загрузки:\n{e}")
        else:
            # Аудио — просто показываем имя файла и иконку
            size_kb = full.stat().st_size // 1024
            self._preview_label.config(image="",
                                       text=f"🎵  {self._filename}\n({size_kb} КБ)")


class CardDialog:
    """Модальный диалог создания / редактирования карточки с медиа."""

    def __init__(self, parent, db, deck_id: int, card_data=None):
        self.db = db
        self.deck_id = deck_id
        self.card_data = card_data   # None → новая карточка
        self.saved = False

        self.win = tk.Toplevel(parent)
        self.win.title("Редактировать карточку" if card_data else "Новая карточка")
        self.win.geometry("620x680")
        self.win.minsize(580, 600)
        self.win.grab_set()          # делаем модальным

        self._build_ui()
        self._load_existing()

        ThemeManager.apply_ttk_style(self.win)
        ThemeManager.style_tk_window(self.win)

    # ── построение интерфейса ────────────────────────────────────────────────

    def _build_ui(self):
        root = ttk.Frame(self.win, padding=16)
        root.pack(fill="both", expand=True)

        # ── Вопрос ──────────────────────────────────────────────────────────
        ttk.Label(root, text="Вопрос", style="Title.TLabel").pack(anchor="w")

        self._q_text = tk.Text(root, height=4, font=("Segoe UI", 11), wrap="word",
                               relief="flat", bd=1, highlightthickness=1)
        self._q_text.pack(fill="x", pady=(4, 8))

        q_media = ttk.Frame(root)
        q_media.pack(fill="x", pady=(0, 12))

        self._q_img = _MediaPicker(q_media, "Изображение к вопросу", "image",
                                   self.db.media_dir)
        self._q_img.pack(side="left", expand=True, fill="x", padx=(0, 6))

        self._q_aud = _MediaPicker(q_media, "Аудио к вопросу", "audio",
                                   self.db.media_dir)
        self._q_aud.pack(side="left", expand=True, fill="x")

        ttk.Separator(root, orient="horizontal").pack(fill="x", pady=8)

        # ── Ответ ────────────────────────────────────────────────────────────
        ttk.Label(root, text="Ответ", style="Title.TLabel").pack(anchor="w")

        self._a_text = tk.Text(root, height=4, font=("Segoe UI", 11), wrap="word",
                               relief="flat", bd=1, highlightthickness=1)
        self._a_text.pack(fill="x", pady=(4, 8))

        a_media = ttk.Frame(root)
        a_media.pack(fill="x", pady=(0, 12))

        self._a_img = _MediaPicker(a_media, "Изображение к ответу", "image",
                                   self.db.media_dir)
        self._a_img.pack(side="left", expand=True, fill="x", padx=(0, 6))

        self._a_aud = _MediaPicker(a_media, "Аудио к ответу", "audio",
                                   self.db.media_dir)
        self._a_aud.pack(side="left", expand=True, fill="x")

        # ── Кнопки ───────────────────────────────────────────────────────────
        btn_row = ttk.Frame(root)
        btn_row.pack(fill="x", pady=(4, 0))

        ttk.Button(btn_row, text="Отмена", command=self.win.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(btn_row, text="Сохранить", style="Accent.TButton",
                   command=self._save).pack(side="right")

    def _load_existing(self):
        """Заполняет поля, если редактируем существующую карточку."""
        if not self.card_data:
            return
        # card_data: (id, question, answer, review_count, correct_count, last_reviewed,
        #             question_image, answer_image, question_audio, answer_audio)
        _, question, answer, *_, q_img, a_img, q_aud, a_aud = self.card_data

        self._q_text.insert("1.0", question or "")
        self._a_text.insert("1.0", answer or "")

        if q_img:
            self._q_img._filename = q_img
            self._q_img._refresh_preview()
        if a_img:
            self._a_img._filename = a_img
            self._a_img._refresh_preview()
        if q_aud:
            self._q_aud._filename = q_aud
            self._q_aud._refresh_preview()
        if a_aud:
            self._a_aud._filename = a_aud
            self._a_aud._refresh_preview()

    # ── сохранение ───────────────────────────────────────────────────────────

    def _save(self):
        question = self._q_text.get("1.0", "end").strip()
        answer   = self._a_text.get("1.0", "end").strip()

        if not question:
            messagebox.showwarning("Ошибка", "Вопрос не может быть пустым.", parent=self.win)
            return
        if not answer:
            messagebox.showwarning("Ошибка", "Ответ не может быть пустым.", parent=self.win)
            return

        q_img = self._q_img.filename
        a_img = self._a_img.filename
        q_aud = self._q_aud.filename
        a_aud = self._a_aud.filename

        if self.card_data:
            self.db.update_card(self.card_data[0], question, answer,
                                q_img, a_img, q_aud, a_aud)
        else:
            self.db.create_card(self.deck_id, question, answer,
                                q_img, a_img, q_aud, a_aud)

        self.saved = True
        self.win.destroy()

    def wait(self):
        self.win.wait_window()
