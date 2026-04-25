import sqlite3
from pathlib import Path
from datetime import datetime


class DatabaseManager:
    def __init__(self, db_name="flashcards.db"):
        project_root = Path(__file__).resolve().parents[2]
        data_dir = project_root / "data"
        data_dir.mkdir(exist_ok=True)

        self.media_dir = data_dir / "media"
        self.media_dir.mkdir(exist_ok=True)

        self.db_path = data_dir / db_name
        self.connection = sqlite3.connect(self.db_path)
        self.cursor = self.connection.cursor()

        self.cursor.execute("PRAGMA foreign_keys = ON")
        self.create_tables()
        self.migrate_cards_table()

    def create_tables(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS decks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                deck_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                review_count INTEGER NOT NULL DEFAULT 0,
                correct_count INTEGER NOT NULL DEFAULT 0,
                last_reviewed TEXT,
                question_image TEXT,
                answer_image TEXT,
                question_audio TEXT,
                answer_audio TEXT,
                FOREIGN KEY (deck_id) REFERENCES decks (id) ON DELETE CASCADE
            )
        """)
        self.connection.commit()

    def migrate_cards_table(self):
        self.cursor.execute("PRAGMA table_info(cards)")
        columns = [col[1] for col in self.cursor.fetchall()]
        migrations = [
            ("review_count",   "ALTER TABLE cards ADD COLUMN review_count INTEGER NOT NULL DEFAULT 0"),
            ("correct_count",  "ALTER TABLE cards ADD COLUMN correct_count INTEGER NOT NULL DEFAULT 0"),
            ("last_reviewed",  "ALTER TABLE cards ADD COLUMN last_reviewed TEXT"),
            ("question_image", "ALTER TABLE cards ADD COLUMN question_image TEXT"),
            ("answer_image",   "ALTER TABLE cards ADD COLUMN answer_image TEXT"),
            ("question_audio", "ALTER TABLE cards ADD COLUMN question_audio TEXT"),
            ("answer_audio",   "ALTER TABLE cards ADD COLUMN answer_audio TEXT"),
        ]
        for col_name, sql in migrations:
            if col_name not in columns:
                self.cursor.execute(sql)
        self.connection.commit()

    def create_deck(self, name):
        try:
            self.cursor.execute("INSERT INTO decks (name) VALUES (?)", (name,))
            self.connection.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_all_decks(self):
        self.cursor.execute("SELECT id, name FROM decks ORDER BY name")
        return self.cursor.fetchall()

    def update_deck(self, deck_id, new_name):
        try:
            self.cursor.execute("UPDATE decks SET name = ? WHERE id = ?", (new_name, deck_id))
            self.connection.commit()
            return self.cursor.rowcount > 0
        except sqlite3.IntegrityError:
            return False

    def delete_deck(self, deck_id):
        self.cursor.execute("DELETE FROM decks WHERE id = ?", (deck_id,))
        self.connection.commit()
        return self.cursor.rowcount > 0

    def create_card(self, deck_id, question, answer,
                    question_image=None, answer_image=None,
                    question_audio=None, answer_audio=None):
        self.cursor.execute("""
            INSERT INTO cards (deck_id, question, answer,
                               question_image, answer_image, question_audio, answer_audio)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (deck_id, question, answer, question_image, answer_image, question_audio, answer_audio))
        self.connection.commit()

    def get_cards_by_deck(self, deck_id):
        self.cursor.execute("""
            SELECT id, question, answer, review_count, correct_count, last_reviewed,
                   question_image, answer_image, question_audio, answer_audio
            FROM cards WHERE deck_id = ? ORDER BY id
        """, (deck_id,))
        return self.cursor.fetchall()

    def update_card(self, card_id, question, answer,
                    question_image=None, answer_image=None,
                    question_audio=None, answer_audio=None):
        self.cursor.execute("""
            UPDATE cards SET question=?, answer=?,
                question_image=?, answer_image=?, question_audio=?, answer_audio=?
            WHERE id=?
        """, (question, answer, question_image, answer_image, question_audio, answer_audio, card_id))
        self.connection.commit()
        return self.cursor.rowcount > 0

    def delete_card(self, card_id):
        self.cursor.execute("DELETE FROM cards WHERE id = ?", (card_id,))
        self.connection.commit()
        return self.cursor.rowcount > 0

    def search_cards(self, keyword):
        like_keyword = f"%{keyword}%"
        self.cursor.execute("""
            SELECT cards.id, decks.name, cards.question, cards.answer
            FROM cards JOIN decks ON cards.deck_id = decks.id
            WHERE cards.question LIKE ? OR cards.answer LIKE ?
            ORDER BY decks.name, cards.id
        """, (like_keyword, like_keyword))
        return self.cursor.fetchall()

    def record_study_result(self, card_id, knew_answer):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if knew_answer:
            self.cursor.execute("""
                UPDATE cards SET review_count=review_count+1,
                    correct_count=correct_count+1, last_reviewed=? WHERE id=?
            """, (now, card_id))
        else:
            self.cursor.execute("""
                UPDATE cards SET review_count=review_count+1, last_reviewed=? WHERE id=?
            """, (now, card_id))
        self.connection.commit()

    def get_deck_statistics(self, deck_id):
        self.cursor.execute("""
            SELECT COUNT(*), COALESCE(SUM(review_count),0), COALESCE(SUM(correct_count),0)
            FROM cards WHERE deck_id=?
        """, (deck_id,))
        total_cards, total_reviews, total_correct = self.cursor.fetchone()
        accuracy = round((total_correct / total_reviews) * 100, 1) if total_reviews > 0 else 0.0
        return {"total_cards": total_cards, "total_reviews": total_reviews,
                "total_correct": total_correct, "accuracy": accuracy}

    def close(self):
        self.connection.close()
