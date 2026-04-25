import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from models.database_manager import DatabaseManager
from views.cards_window import CardsWindow
from theme import ThemeManager


class FlashcardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Flashcards")
        self.root.geometry("780x540")
        self.root.minsize(780, 540)

        self.db = DatabaseManager()

        self.main_frame = ttk.Frame(self.root, padding=20)
        self.main_frame.pack(fill="both", expand=True)

        self.header_frame = ttk.Frame(self.main_frame)
        self.header_frame.pack(fill="x", pady=(0, 15))

        self.title_label = ttk.Label(
            self.header_frame,
            text="Мои колоды",
            style="Title.TLabel"
        )
        self.title_label.pack(side="left")

        self.right_header_frame = ttk.Frame(self.header_frame)
        self.right_header_frame.pack(side="right")

        self.theme_button = ttk.Button(
            self.right_header_frame,
            text="Сменить тему",
            command=self.toggle_theme
        )
        self.theme_button.pack(side="right", padx=(10, 0))

        self.count_label = ttk.Label(
            self.right_header_frame,
            text="",
            style="Muted.TLabel"
        )
        self.count_label.pack(side="right")

        self.list_frame = ttk.LabelFrame(
            self.main_frame,
            text="Список колод",
            padding=12
        )
        self.list_frame.pack(fill="both", expand=True)

        self.decks_listbox = tk.Listbox(
            self.list_frame,
            font=("Segoe UI", 11),
            activestyle="none",
            selectmode=tk.SINGLE,
            highlightthickness=1
        )
        self.decks_listbox.pack(fill="both", expand=True)

        self.decks_listbox.bind("<Double-Button-1>", self.open_deck_by_double_click)
        self.decks_listbox.bind("<Return>", lambda e: self.open_deck())
        self.decks_listbox.bind("<Delete>", lambda e: self.delete_deck())

        self.buttons_frame = ttk.Frame(self.main_frame)
        self.buttons_frame.pack(fill="x", pady=(15, 10))

        self.add_button = ttk.Button(
            self.buttons_frame,
            text="Добавить",
            style="Accent.TButton",
            command=self.add_deck
        )
        self.add_button.grid(row=0, column=0, padx=5)

        self.rename_button = ttk.Button(
            self.buttons_frame,
            text="Переименовать",
            command=self.rename_deck
        )
        self.rename_button.grid(row=0, column=1, padx=5)

        self.delete_button = ttk.Button(
            self.buttons_frame,
            text="Удалить",
            command=self.delete_deck
        )
        self.delete_button.grid(row=0, column=2, padx=5)

        self.open_button = ttk.Button(
            self.buttons_frame,
            text="Открыть колоду",
            command=self.open_deck
        )
        self.open_button.grid(row=0, column=3, padx=5)

        self.about_button = ttk.Button(
            self.buttons_frame,
            text="О программе",
            command=self.show_about
        )
        self.about_button.grid(row=0, column=4, padx=5)

        self.status_label = ttk.Label(
            self.main_frame,
            text="Готово",
            style="Status.TLabel",
            anchor="w"
        )
        self.status_label.pack(fill="x")

        self.deck_data = []
        self.apply_theme()
        self.load_decks()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def apply_theme(self):
        ThemeManager.apply_ttk_style(self.root)
        ThemeManager.style_tk_window(self.root)
        ThemeManager.style_listbox(self.decks_listbox)

    def toggle_theme(self):
        ThemeManager.toggle_theme()
        self.apply_theme()
        self.set_status(f"Тема переключена: {ThemeManager.current_theme}")

    def set_status(self, text):
        self.status_label.config(text=text)

    def load_decks(self):
        self.decks_listbox.delete(0, tk.END)
        self.deck_data = self.db.get_all_decks()

        for _, deck_name in self.deck_data:
            self.decks_listbox.insert(tk.END, deck_name)

        self.count_label.config(text=f"Всего колод: {len(self.deck_data)}")
        self.set_status("Список колод обновлён.")

    def add_deck(self):
        name = simpledialog.askstring("Новая колода", "Введите название колоды:")
        if name is None:
            return

        name = name.strip()
        if not name:
            messagebox.showwarning("Ошибка", "Название колоды не может быть пустым.")
            return

        success = self.db.create_deck(name)

        if success:
            self.load_decks()
            self.set_status(f"Колода «{name}» создана.")
        else:
            messagebox.showerror("Ошибка", "Колода с таким названием уже существует.")

    def get_selected_deck_id(self):
        selected_index = self.decks_listbox.curselection()

        if not selected_index:
            return None

        return self.deck_data[selected_index[0]][0]

    def rename_deck(self):
        deck_id = self.get_selected_deck_id()

        if deck_id is None:
            messagebox.showwarning("Ошибка", "Сначала выберите колоду.")
            return

        current_index = self.decks_listbox.curselection()[0]
        current_name = self.deck_data[current_index][1]

        new_name = simpledialog.askstring(
            "Переименование",
            "Введите новое название колоды:",
            initialvalue=current_name
        )

        if new_name is None:
            return

        new_name = new_name.strip()
        if not new_name:
            messagebox.showwarning("Ошибка", "Название колоды не может быть пустым.")
            return

        success = self.db.update_deck(deck_id, new_name)

        if success:
            self.load_decks()
            self.set_status("Название колоды изменено.")
        else:
            messagebox.showerror("Ошибка", "Не удалось переименовать колоду.")

    def delete_deck(self):
        deck_id = self.get_selected_deck_id()

        if deck_id is None:
            messagebox.showwarning("Ошибка", "Сначала выберите колоду.")
            return

        answer = messagebox.askyesno(
            "Подтверждение",
            "Вы действительно хотите удалить колоду вместе со всеми карточками?"
        )

        if answer:
            self.db.delete_deck(deck_id)
            self.load_decks()
            self.set_status("Колода удалена.")

    def open_deck(self):
        deck_id = self.get_selected_deck_id()

        if deck_id is None:
            messagebox.showwarning("Ошибка", "Сначала выберите колоду.")
            return

        current_index = self.decks_listbox.curselection()[0]
        deck_name = self.deck_data[current_index][1]

        CardsWindow(self.root, self.db, deck_id, deck_name)
        self.set_status(f"Открыта колода: {deck_name}")

    def open_deck_by_double_click(self, event):
        if self.decks_listbox.curselection():
            self.open_deck()

    def show_about(self):
        messagebox.showinfo(
            "О программе",
            "Flashcards\n\n"
            "Десктоп-приложение для создания, хранения и изучения учебных карточек.\n"
            "Поддерживает поиск, режим изучения, статистику и экспорт/импорт."
        )

    def on_close(self):
        self.db.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = FlashcardApp(root)
    root.mainloop()