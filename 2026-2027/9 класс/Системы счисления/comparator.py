import tkinter as tk
import random

SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

def to_sub(n):
    return str(n).translate(SUBSCRIPTS)

def to_base(num, base):
    digits = "0123456789ABCDEF"
    if num == 0:
        return "0"
    res = ""
    while num > 0:
        res = digits[num % base] + res
        num //= base
    return res

class CompareGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Сравнение чисел в разных СС (ОГЭ №10)")
        self.root.geometry("860x520")
        self.root.resizable(False, False)

        self.score = 0
        self.streak = 0
        self.rows = []         # Виджеты и данные для 4 пар
        self.is_checked = False

        self.setup_ui()
        self.new_level()

    def setup_ui(self):
        # Верхняя панель
        top_frame = tk.Frame(self.root, pady=15, padx=25)
        top_frame.pack(fill=tk.X)

        self.lbl_level = tk.Label(
            top_frame, text="УРОВЕНЬ: БАЗОВЫЙ", font=("Arial", 13, "bold"),
            fg="white", bg="#1565c0", padx=12, pady=4
        )
        self.lbl_level.pack(side=tk.LEFT)

        self.lbl_stats = tk.Label(
            top_frame, text="Решено блоков: 0  |  Серия: 0",
            font=("Arial", 13, "bold"), fg="#333333"
        )
        self.lbl_stats.pack(side=tk.RIGHT)

        # Короткая подсказка по управлению
        tk.Label(
            self.root,
            text="Кликните на большее число или на центральную кнопку, если числа равны",
            font=("Arial", 11), fg="#555555"
        ).pack(pady=2)

        # Контейнер для 4 строк сравнения
        self.rows_frame = tk.Frame(self.root, pady=10)
        self.rows_frame.pack(fill=tk.BOTH, expand=True, padx=30)

        # Нижняя панель кнопок
        btn_frame = tk.Frame(self.root, pady=15)
        btn_frame.pack()

        self.btn_action = tk.Button(
            btn_frame, text="Проверить", font=("Arial", 13, "bold"),
            bg="#2e7d32", fg="white", padx=30, pady=8, command=self.on_action_click
        )
        self.btn_action.pack(side=tk.LEFT, padx=10)

        self.btn_skip = tk.Button(
            btn_frame, text="Пропустить", font=("Arial", 11),
            padx=15, pady=8, command=self.skip_level
        )
        self.btn_skip.pack(side=tk.LEFT, padx=10)

    def update_stats_ui(self):
        self.lbl_stats.config(text=f"Решено блоков: {self.score}  |  Серия: {self.streak}")

    def skip_level(self):
        self.streak = 0
        self.update_stats_ui()
        self.new_level()

    def generate_pair(self):
        # Настройка сложности в зависимости от серии
        if self.streak < 2:
            bases = [2, 8, 10, 16]
            val1 = random.randint(15, 63)
        elif self.streak < 4:
            bases = [2, 3, 4, 5, 6, 7, 8, 10, 16]
            val1 = random.randint(32, 255)
        else:
            bases = list(range(2, 17))
            val1 = random.randint(100, 1023)

        b1, b2 = random.sample(bases, 2)

        # 25% шанс сделать числа равными, 75% — близкими друг к другу
        if random.random() < 0.25:
            val2 = val1
        else:
            delta = random.choice([-4, -3, -2, -1, 1, 2, 3, 4])
            val2 = max(1, val1 + delta)

        str1 = f"{to_base(val1, b1)}{to_sub(b1)}"
        str2 = f"{to_base(val2, b2)}{to_sub(b2)}"
        return val1, str1, val2, str2

    def new_level(self):
        self.is_checked = False
        self.btn_action.config(text="Проверить", bg="#2e7d32")

        # Обновляем индикатор сложности
        if self.streak < 2:
            self.lbl_level.config(text="СС: 2, 8, 10, 16", bg="#1565c0")
        elif self.streak < 4:
            self.lbl_level.config(text="СС: ОТ 2 ДО 16 (СРЕДНИЙ)", bg="#6a1b9a")
        else:
            self.lbl_level.config(text="СС: ОТ 2 ДО 16 (СЛОЖНЫЙ)", bg="#c62828")

        for widget in self.rows_frame.winfo_children():
            widget.destroy()
        self.rows.clear()

        for i in range(4):
            val1, str1, val2, str2 = self.generate_pair()

            row_frame = tk.Frame(self.rows_frame, bg="#f5f5f5", pady=6, padx=10, highlightthickness=1, highlightbackground="#dcdcdc")
            row_frame.pack(fill=tk.X, pady=5)

            # Кнопка левого числа
            btn_left = tk.Button(
                row_frame, text=str1, font=("Consolas", 16, "bold"),
                width=14, bg="white", relief="groove", cursor="hand2",
                command=lambda idx=i: self.set_sign(idx, ">")
            )
            btn_left.pack(side=tk.LEFT, padx=(40, 10))

            # Центральная кнопка знака (клик по ней ставит '=')
            btn_sign = tk.Button(
                row_frame, text="?", font=("Arial", 16, "bold"),
                width=4, bg="#e0e0e0", fg="#555555", relief="ridge", cursor="hand2",
                command=lambda idx=i: self.set_sign(idx, "=")
            )
            btn_sign.pack(side=tk.LEFT, padx=10)

            # Кнопка правого числа
            btn_right = tk.Button(
                row_frame, text=str2, font=("Consolas", 16, "bold"),
                width=14, bg="white", relief="groove", cursor="hand2",
                command=lambda idx=i: self.set_sign(idx, "<")
            )
            btn_right.pack(side=tk.LEFT, padx=10)

            # Комментарий в 10-ричной системе (появляется после проверки)
            lbl_comment = tk.Label(
                row_frame, text="", font=("Arial", 12, "bold"),
                bg="#f5f5f5", fg="#333333"
            )
            lbl_comment.pack(side=tk.RIGHT, padx=15)

            self.rows.append({
                "frame": row_frame,
                "val1": val1,
                "val2": val2,
                "user_sign": None,
                "btn_left": btn_left,
                "btn_sign": btn_sign,
                "btn_right": btn_right,
                "lbl_comment": lbl_comment
            })

    def set_sign(self, idx, sign):
        if self.is_checked:
            return

        row = self.rows[idx]
        row["user_sign"] = sign
        row["btn_sign"].config(text=sign, bg="#bbdefb", fg="#0d47a1")

        # Подсвечиваем выбранное число для наглядности
        row["btn_left"].config(bg="#e3f2fd" if sign == ">" else "white")
        row["btn_right"].config(bg="#e3f2fd" if sign == "<" else "white")

    def on_action_click(self):
        if not self.is_checked:
            self.validate_all()
        else:
            self.new_level()

    def validate_all(self):
        # Проверяем, что ученик расставил знаки во всех 4 строках
        if any(r["user_sign"] is None for r in self.rows):
            for r in self.rows:
                if r["user_sign"] is None:
                    r["btn_sign"].config(bg="#ffe082")
            return

        self.is_checked = True
        all_correct = True

        for r in self.rows:
            v1, v2 = r["val1"], r["val2"]
            correct_sign = ">" if v1 > v2 else ("<" if v1 < v2 else "=")
            is_ok = (r["user_sign"] == correct_sign)

            if is_ok:
                bg_color = "#c8e6c9"  # Зеленый
                comment = f"✓  {v1}₁₀ {correct_sign} {v2}₁₀"
                fg_comment = "#1b5e20"
            else:
                all_correct = False
                bg_color = "#ffcdd2"  # Красный
                comment = f"✗  {v1}₁₀ {correct_sign} {v2}₁₀"
                fg_comment = "#b71c1c"

            r["frame"].config(bg=bg_color)
            r["lbl_comment"].config(text=comment, bg=bg_color, fg=fg_comment)
            r["btn_sign"].config(text=r["user_sign"], bg="white", fg=fg_comment)

        if all_correct:
            self.score += 1
            self.streak += 1
            self.update_stats_ui()
            self.btn_action.config(text="Следующий блок →", bg="#1565c0")
        else:
            self.streak = 0
            self.update_stats_ui()
            self.btn_action.config(text="Попробовать новый блок →", bg="#d32f2f")

if __name__ == "__main__":
    root = tk.Tk()
    game = CompareGame(root)
    root.mainloop()
 
