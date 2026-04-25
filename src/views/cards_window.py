import json
import tkinter as tk
from tkinter import messagebox, filedialog, ttk

from views.card_dialog import CardDialog
from views.study_window import StudyWindow
from theme import ThemeManager


class CardsWindow:
    def __init__(self, parent, db, deck_id, deck_name):
        self.db = db
        self.deck_id = deck_id
        self.deck_name = deck_name

        self.window = tk.Toplevel(parent)
        self.window.title(f"Колода: {deck_name}")
        self.window.geometry("1000x660")
        self.window.minsize(1000, 660)

        self.main_frame = ttk.Frame(self.window, padding=18)
        self.main_frame.pack(fill="both", expand=True)

        # ── Заголовок ────────────────────────────────────────────────────────
        self.header_frame = ttk.Frame(self.main_frame)
        self.header_frame.pack(fill="x", pady=(0, 12))

        ttk.Label(self.header_frame,
                  text=f"Карточки колоды: {deck_name}",
                  style="Title.TLabel").pack(side="left")

        self.header_right = ttk.Frame(self.header_frame)
        self.header_right.pack(side="right")

        ttk.Button(self.header_right, text="Сменить тему",
                   command=self.toggle_theme).pack(side="right", padx=(10, 0))

        self.count_label = ttk.Label(self.header_right, text="", style="Muted.TLabel")
        self.count_label.pack(side="right")

        self.stats_label = ttk.Label(self.main_frame, text="", style="Muted.TLabel")
        self.stats_label.pack(anchor="w", pady=(0, 10))

        # ── Поиск ────────────────────────────────────────────────────────────
        search_frame = ttk.Frame(self.main_frame)
        search_frame.pack(fill="x", pady=(0, 12))

        self.search_entry = ttk.Entry(search_frame, width=45)
        self.search_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
        self.search_entry.bind("<Return>", lambda e: self.search_cards())

        ttk.Button(search_frame, text="Поиск", style="Accent.TButton",
                   command=self.search_cards).grid(row=0, column=1, padx=4)
        ttk.Button(search_frame, text="Сбросить",
                   command=self.reset_search).grid(row=0, column=2, padx=4)
        search_frame.columnconfigure(0, weight=1)

        # ── Список карточек ───────────────────────────────────────────────────
        list_frame = ttk.LabelFrame(self.main_frame, text="Карточки", padding=10)
        list_frame.pack(fill="both", expand=True)

        self.cards_listbox = tk.Listbox(list_frame, font=("Segoe UI", 11),
                                        activestyle="none", selectmode=tk.SINGLE,
                                        highlightthickness=1)
        self.cards_listbox.pack(fill="both", expand=True)
        self.cards_listbox.bind("<Double-Button-1>", lambda e: self.edit_card())
        self.cards_listbox.bind("<Delete>", lambda e: self.delete_card())
        self.cards_listbox.bind("<Return>", lambda e: self.edit_card())

        # ── Кнопки ───────────────────────────────────────────────────────────
        btn_frame = ttk.Frame(self.main_frame)
        btn_frame.pack(fill="x", pady=(14, 10))

        buttons = [
            ("Добавить",      self.add_card,    "Accent.TButton"),
            ("Редактировать", self.edit_card,   "TButton"),
            ("Удалить",       self.delete_card, "TButton"),
            ("Учить",         self.study_cards, "Accent.TButton"),
            ("Экспорт",       self.export_cards,"TButton"),
            ("Импорт",        self.import_cards,"TButton"),
        ]
        for i, (text, cmd, style) in enumerate(buttons):
            ttk.Button(btn_frame, text=text, command=cmd, style=style).grid(
                row=0, column=i, padx=5, sticky="ew")
            btn_frame.columnconfigure(i, weight=1)

        self.status_label = ttk.Label(self.main_frame, text="Готово",
                                      style="Status.TLabel", anchor="w")
        self.status_label.pack(fill="x")

        self.card_data = []
        self.apply_theme()
        self.load_cards()

    # ── Тема ─────────────────────────────────────────────────────────────────

    def apply_theme(self):
        ThemeManager.apply_ttk_style(self.window)
        ThemeManager.style_tk_window(self.window)
        ThemeManager.style_listbox(self.cards_listbox)

    def toggle_theme(self):
        ThemeManager.toggle_theme()
        self.apply_theme()
        self.set_status(f"Тема переключена: {ThemeManager.current_theme}")

    def set_status(self, text):
        self.status_label.config(text=text)

    # ── Загрузка данных ───────────────────────────────────────────────────────

    def load_cards(self):
        self.cards_listbox.delete(0, tk.END)
        self.card_data = self.db.get_cards_by_deck(self.deck_id)

        for card in self.card_data:
            _, question, answer, review_count, correct_count, _, q_img, a_img, q_aud, a_aud = card
            icons = self._media_icons(q_img, a_img, q_aud, a_aud)
            self.cards_listbox.insert(
                tk.END,
                f"{icons}Вопрос: {question}    |    Ответ: {answer}"
                f"    |    Повторы: {review_count}    |    Верно: {correct_count}"
            )

        self.count_label.config(text=f"Всего карточек: {len(self.card_data)}")
        self._update_stats()
        self.set_status("Список карточек обновлён.")

    @staticmethod
    def _media_icons(q_img, a_img, q_aud, a_aud) -> str:
        """Возвращает строку с иконками медиа для отображения в списке."""
        icons = ""
        if q_img or a_img:
            icons += "🖼 "
        if q_aud or a_aud:
            icons += "🔊 "
        return icons

    def _update_stats(self):
        s = self.db.get_deck_statistics(self.deck_id)
        self.stats_label.config(
            text=(f"Статистика: карточек — {s['total_cards']}, "
                  f"повторов — {s['total_reviews']}, "
                  f"верных — {s['total_correct']}, "
                  f"точность — {s['accuracy']}%")
        )

    # ── Поиск ────────────────────────────────────────────────────────────────

    def reset_search(self):
        self.search_entry.delete(0, tk.END)
        self.load_cards()

    def search_cards(self):
        keyword = self.search_entry.get().strip()
        if not keyword:
            messagebox.showwarning("Ошибка", "Введите текст для поиска.")
            return

        all_results = self.db.search_cards(keyword)
        deck_cards = self.db.get_cards_by_deck(self.deck_id)
        stats_map = {c[0]: c for c in deck_cards}

        filtered = []
        for card_id, deck_name, question, answer in all_results:
            if deck_name == self.deck_name and card_id in stats_map:
                filtered.append(stats_map[card_id])

        self.cards_listbox.delete(0, tk.END)
        self.card_data = filtered

        if not filtered:
            messagebox.showinfo("Поиск", "Ничего не найдено.")
            self.set_status(f"По запросу «{keyword}» ничего не найдено.")
        else:
            for card in filtered:
                _, question, answer, rev, cor, _, q_img, a_img, q_aud, a_aud = card
                icons = self._media_icons(q_img, a_img, q_aud, a_aud)
                self.cards_listbox.insert(
                    tk.END,
                    f"{icons}Вопрос: {question}    |    Ответ: {answer}"
                    f"    |    Повторы: {rev}    |    Верно: {cor}"
                )
            self.set_status(f"Найдено карточек: {len(filtered)}")

        self.count_label.config(text=f"Всего карточек: {len(self.card_data)}")

    # ── CRUD карточек ─────────────────────────────────────────────────────────

    def _get_selected_card(self):
        sel = self.cards_listbox.curselection()
        return self.card_data[sel[0]] if sel else None

    def add_card(self):
        dlg = CardDialog(self.window, self.db, self.deck_id)
        dlg.wait()
        if dlg.saved:
            self.load_cards()
            self.set_status("Карточка добавлена.")

    def edit_card(self):
        card = self._get_selected_card()
        if card is None:
            messagebox.showwarning("Ошибка", "Выберите карточку.")
            return
        dlg = CardDialog(self.window, self.db, self.deck_id, card_data=card)
        dlg.wait()
        if dlg.saved:
            self.load_cards()
            self.set_status("Карточка изменена.")

    def delete_card(self):
        card = self._get_selected_card()
        if card is None:
            messagebox.showwarning("Ошибка", "Выберите карточку.")
            return
        if messagebox.askyesno("Удаление", "Удалить карточку?"):
            self.db.delete_card(card[0])
            self.load_cards()
            self.set_status("Карточка удалена.")

    # ── Изучение ──────────────────────────────────────────────────────────────

    def study_cards(self):
        StudyWindow(self.window, self.db, self.deck_id, self.deck_name,
                    on_finish=self.load_cards)
        self.set_status("Открыт режим изучения.")

    # ── Экспорт / Импорт ──────────────────────────────────────────────────────

    def export_cards(self):
        cards = self.db.get_cards_by_deck(self.deck_id)
        if not cards:
            messagebox.showinfo("Экспорт", "В колоде нет карточек.")
            return

        path = filedialog.asksaveasfilename(
            title="Сохранить карточки", defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("Все файлы", "*.*")])
        if not path:
            return

        data = {
            "deck_name": self.deck_name,
            "cards": [
                {"question": c[1], "answer": c[2],
                 "question_image": c[6], "answer_image": c[7],
                 "question_audio": c[8], "answer_audio": c[9]}
                for c in cards
            ]
        }
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("Экспорт", "Карточки успешно экспортированы.")
            self.set_status(f"Экспорт: {path}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось выполнить экспорт.\n{e}")

    def import_cards(self):
        path = filedialog.askopenfilename(
            title="Выбрать файл", filetypes=[("JSON", "*.json"), ("Все файлы", "*.*")])
        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            cards = data.get("cards", [])
            if not isinstance(cards, list) or not cards:
                messagebox.showwarning("Импорт", "Файл не содержит карточек.")
                return

            count = 0
            for c in cards:
                q = str(c.get("question", "")).strip()
                a = str(c.get("answer", "")).strip()
                if q and a:
                    self.db.create_card(
                        self.deck_id, q, a,
                        c.get("question_image"), c.get("answer_image"),
                        c.get("question_audio"), c.get("answer_audio"),
                    )
                    count += 1

            self.load_cards()
            messagebox.showinfo("Импорт", f"Импортировано карточек: {count}")
            self.set_status(f"Импортировано: {count}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось выполнить импорт.\n{e}")
