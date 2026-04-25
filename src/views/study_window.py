import random
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from theme import ThemeManager

try:
    import pygame
    pygame.mixer.init()
    _PYGAME_OK = True
except Exception:
    _PYGAME_OK = False

PREVIEW_MAX = (500, 300)


class StudyWindow:
    def __init__(self, parent, db, deck_id, deck_name, on_finish=None):
        self.db = db
        self.deck_id = deck_id
        self.deck_name = deck_name
        self.on_finish = on_finish
        self.media_dir: Path = db.media_dir

        self.original_cards = self.db.get_cards_by_deck(self.deck_id)
        self.cards = self.original_cards[:]
        self.current_index = 0
        self.answer_shown = False
        self.session_total = 0
        self.session_correct = 0
        self._photo = None          # удерживаем ссылку на PhotoImage

        if not self.cards:
            messagebox.showinfo("Нет карточек",
                                "В этой колоде пока нет карточек для изучения.")
            return

        self.window = tk.Toplevel(parent)
        self.window.title(f"Режим изучения: {deck_name}")
        self.window.geometry("960x680")
        self.window.minsize(920, 620)

        self._build_ui()
        self.apply_theme()
        self.show_question()
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)

    # ── Интерфейс ─────────────────────────────────────────────────────────────

    def _build_ui(self):
        main = ttk.Frame(self.window, padding=20)
        main.pack(fill="both", expand=True)
        self.main_frame = main

        # Заголовок
        hdr = ttk.Frame(main)
        hdr.pack(fill="x", pady=(0, 10))
        ttk.Label(hdr, text=f"Изучение колоды: {self.deck_name}",
                  style="Title.TLabel").pack(side="left")
        ttk.Button(hdr, text="Сменить тему", command=self.toggle_theme).pack(side="right")

        self.counter_label = ttk.Label(main, text="", style="Muted.TLabel")
        self.counter_label.pack(anchor="w", pady=(0, 4))

        self.stats_label = ttk.Label(main, text="", style="Muted.TLabel")
        self.stats_label.pack(anchor="w", pady=(0, 10))

        # Карточка
        card_container = ttk.Frame(main)
        card_container.pack(fill="both", expand=True, pady=(8, 14))

        self.card_frame = tk.Frame(card_container, bd=1, relief="solid", highlightthickness=1)
        self.card_frame.pack(fill="both", expand=True)

        self.card_type_label = ttk.Label(self.card_frame, text="", style="CardType.TLabel")
        self.card_type_label.pack(pady=(18, 6))

        self.card_text_label = ttk.Label(self.card_frame, text="",
                                         style="CardText.TLabel",
                                         wraplength=700, justify="center")
        self.card_text_label.pack(padx=30, pady=(0, 8))

        # Изображение
        self.image_label = ttk.Label(self.card_frame, text="")
        self.image_label.pack(pady=(0, 6))

        # Аудио-кнопка
        self.audio_btn = ttk.Button(self.card_frame, text="▶  Воспроизвести аудио",
                                    command=self._play_audio)
        # не пакуем — покажем только если есть аудио
        self._current_audio: str | None = None

        ttk.Label(main, text="Enter / Space — показать ответ или перейти дальше",
                  style="Muted.TLabel").pack(pady=(0, 10))

        # Кнопки управления
        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill="x")
        self.button_refs = {}

        buttons = [
            ("Показать ответ",   self.show_answer,   "Accent.TButton"),
            ("Знаю",             self.mark_known,    "Accent.TButton"),
            ("Повторить",        self.mark_repeat,   "TButton"),
            ("Следующая",        self.next_card,     "TButton"),
            ("Перемешать",       self.shuffle_cards, "TButton"),
            ("Начать заново",    self.restart_study, "TButton"),
        ]
        for i, (text, cmd, style) in enumerate(buttons):
            btn = ttk.Button(btn_frame, text=text, command=cmd, style=style)
            btn.grid(row=0, column=i, padx=4, sticky="ew")
            btn_frame.columnconfigure(i, weight=1)
            self.button_refs[text] = btn

        self.show_answer_btn = self.button_refs["Показать ответ"]
        self.know_btn        = self.button_refs["Знаю"]
        self.repeat_btn      = self.button_refs["Повторить"]

        self.window.bind("<Return>", self.handle_enter)
        self.window.bind("<space>",  self.handle_space)
        self.window.bind("<Right>",  lambda e: self.next_card())

    # ── Тема ─────────────────────────────────────────────────────────────────

    def apply_theme(self):
        ThemeManager.apply_ttk_style(self.window)
        ThemeManager.style_tk_window(self.window)
        c = ThemeManager.get_colors()
        self.card_frame.configure(bg=c["panel"], highlightbackground=c["border"])

    def toggle_theme(self):
        ThemeManager.toggle_theme()
        self.apply_theme()

    # ── Показ карточки ────────────────────────────────────────────────────────

    def _current_card(self):
        return self.cards[self.current_index]

    def show_question(self):
        card = self._current_card()
        # (id, question, answer, rev, cor, last, q_img, a_img, q_aud, a_aud)
        card_id, question, answer, rev, cor, last, q_img, a_img, q_aud, a_aud = card
        self.answer_shown = False

        self.counter_label.config(
            text=f"Карточка {self.current_index + 1} из {len(self.cards)}")
        self.card_type_label.config(text="Вопрос")
        self.card_text_label.config(text=question)

        self._show_media(q_img, q_aud)

        self.show_answer_btn.config(state="normal")
        self.know_btn.config(state="disabled")
        self.repeat_btn.config(state="disabled")
        self._update_session_stats()

    def show_answer(self):
        if not self.cards or self.answer_shown:
            return
        card = self._current_card()
        _, question, answer, *_, q_img, a_img, q_aud, a_aud = card
        self.answer_shown = True

        self.card_type_label.config(text="Ответ")
        self.card_text_label.config(text=answer)
        self._show_media(a_img, a_aud)

        self.show_answer_btn.config(state="disabled")
        self.know_btn.config(state="normal")
        self.repeat_btn.config(state="normal")

    def _show_media(self, image_name: str | None, audio_name: str | None):
        """Обновляет виджеты изображения и аудио для текущей стороны карточки."""
        # Изображение
        self._photo = None
        if image_name:
            img_path = self.media_dir / image_name
            if img_path.exists():
                try:
                    img = Image.open(img_path)
                    img.thumbnail(PREVIEW_MAX, Image.LANCZOS)
                    self._photo = ImageTk.PhotoImage(img)
                    self.image_label.config(image=self._photo, text="")
                except Exception:
                    self.image_label.config(image="", text="⚠ Не удалось загрузить изображение")
            else:
                self.image_label.config(image="", text="⚠ Файл изображения не найден")
        else:
            self.image_label.config(image="", text="")

        # Аудио
        self._current_audio = audio_name
        if audio_name and (self.media_dir / audio_name).exists():
            self.audio_btn.pack(pady=(0, 12))
            # Авто-воспроизведение
            self._play_audio()
        else:
            self.audio_btn.pack_forget()

    def _play_audio(self):
        if not self._current_audio:
            return
        path = self.media_dir / self._current_audio
        if not path.exists():
            messagebox.showwarning("Аудио", f"Файл не найден:\n{path.name}",
                                   parent=self.window)
            return
        if not _PYGAME_OK:
            messagebox.showwarning("Аудио",
                                   "pygame не установлен — воспроизведение недоступно.\n"
                                   "Установите: pip install pygame",
                                   parent=self.window)
            return

        def _run():
            try:
                pygame.mixer.music.load(str(path))
                pygame.mixer.music.play()
            except Exception as e:
                self.window.after(0, lambda: messagebox.showerror(
                    "Аудио", f"Ошибка воспроизведения:\n{e}", parent=self.window))

        threading.Thread(target=_run, daemon=True).start()

    # ── Сессия ───────────────────────────────────────────────────────────────

    def _update_session_stats(self):
        acc = round((self.session_correct / self.session_total) * 100, 1) if self.session_total else 0
        self.stats_label.config(
            text=(f"Сессия: ответов — {self.session_total}, "
                  f"верных — {self.session_correct}, "
                  f"точность — {acc}%"))

    def mark_known(self):
        if not self.answer_shown:
            return
        self.db.record_study_result(self._current_card()[0], True)
        self.session_total += 1
        self.session_correct += 1
        self._refresh_cards()
        self.next_card()

    def mark_repeat(self):
        if not self.answer_shown:
            return
        self.db.record_study_result(self._current_card()[0], False)
        self.session_total += 1
        self._refresh_cards()
        self.next_card()

    def _refresh_cards(self):
        current_id = self._current_card()[0]
        updated = self.db.get_cards_by_deck(self.deck_id)
        self.original_cards = updated[:]
        self.cards = updated[:]
        for idx, c in enumerate(self.cards):
            if c[0] == current_id:
                self.current_index = idx
                break

    def next_card(self):
        if not self.cards:
            return
        self.current_index += 1
        if self.current_index >= len(self.cards):
            messagebox.showinfo("Завершено", "Вы дошли до конца колоды. Начинаем заново.")
            self.current_index = 0
        self.show_question()

    def shuffle_cards(self):
        if len(self.cards) < 2:
            messagebox.showinfo("Перемешивание", "Нужно хотя бы 2 карточки.")
            return
        random.shuffle(self.cards)
        self.current_index = 0
        self.show_question()

    def restart_study(self):
        self.original_cards = self.db.get_cards_by_deck(self.deck_id)
        self.cards = self.original_cards[:]
        self.current_index = 0
        self.session_total = 0
        self.session_correct = 0
        self.show_question()

    def handle_enter(self, event):
        if self.answer_shown:
            self.next_card()
        else:
            self.show_answer()

    def handle_space(self, event):
        self.handle_enter(event)

    def on_close(self):
        if _PYGAME_OK:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        if self.on_finish:
            self.on_finish()
        self.window.destroy()
