import tkinter as tk
from tkinter import messagebox
import random

class BarcodeGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Сканер штрихкодов")
        self.root.geometry("900x500")
        self.root.resizable(False, False)

        # Состояние игры
        self.score = 0
        self.streak = 0
        self.mode = "decode"    # "decode" (2 -> 8/16) или "encode" (8/16 -> 2)
        self.base = 8
        self.group_size = 3
        
        # Данные уровня
        self.bits = ""
        self.target_code = ""
        self.user_bits = []
        self.dividers = set()
        self.is_sliced = False
        self.entries = []

        # Геометрия штрихкода
        self.bar_w = 46
        self.bar_h = 150
        self.start_y = 55

        self.setup_ui()
        self.new_level()

    def setup_ui(self):
        # Верхняя панель: Бейдж основания + Задание + Счетчик
        top_frame = tk.Frame(self.root, pady=12, padx=20)
        top_frame.pack(fill=tk.X)

        self.lbl_base = tk.Label(
            top_frame, text="СС: 8", font=("Arial", 16, "bold"),
            fg="white", bg="#1565c0", padx=14, pady=4
        )
        self.lbl_base.pack(side=tk.LEFT)

        self.lbl_task = tk.Label(top_frame, text="", font=("Arial", 16, "bold"))
        self.lbl_task.pack(side=tk.LEFT, padx=20)

        self.lbl_stats = tk.Label(
            top_frame, text="Решено: 0  |  Серия: 0",
            font=("Arial", 12, "bold"), fg="#333333"
        )
        self.lbl_stats.pack(side=tk.RIGHT)

        # Короткий статус (только при ошибках или смене этапа)
        self.lbl_status = tk.Label(self.root, text="", font=("Arial", 11, "bold"), height=1)
        self.lbl_status.pack(pady=2)

        # Холст со штрихкодом
        self.canvas = tk.Canvas(
            self.root, width=860, height=250, bg="#f5f5f5",
            highlightthickness=1, highlightbackground="#cccccc"
        )
        self.canvas.pack(pady=8)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        # Контейнер для полей ввода
        self.input_frame = tk.Frame(self.root, height=55)
        self.input_frame.pack(pady=4)

        # Кнопки
        btn_frame = tk.Frame(self.root, pady=8)
        btn_frame.pack()

        self.btn_action = tk.Button(
            btn_frame, text="Проверить", font=("Arial", 12, "bold"),
            bg="#2e7d32", fg="white", padx=25, pady=6, command=self.check_step
        )
        self.btn_action.pack(side=tk.LEFT, padx=10)

        self.btn_skip = tk.Button(
            btn_frame, text="Пропустить", font=("Arial", 11),
            padx=15, pady=6, command=self.skip_level
        )
        self.btn_skip.pack(side=tk.LEFT, padx=10)

    def update_stats_ui(self):
        self.lbl_stats.config(text=f"Решено: {self.score}  |  Серия: {self.streak}")

    def skip_level(self):
        self.streak = 0
        self.update_stats_ui()
        self.new_level()

    def new_level(self):
        self.base = random.choice([8, 16])
        self.group_size = 3 if self.base == 8 else 4

        # Визуальное разделение оснований
        if self.base == 8:
            self.lbl_base.config(text="ОСНОВАНИЕ: 8", bg="#1565c0")  # Синий
        else:
            self.lbl_base.config(text="ОСНОВАНИЕ: 16", bg="#6a1b9a") # Фиолетовый

        # Выбор режима (обратный режим открывается с серии >= 2)
        if self.streak >= 2:
            self.mode = random.choice(["decode", "encode"])
        else:
            self.mode = "decode"

        # Динамическая длина штрихкода в зависимости от серии
        if self.streak < 2:
            min_bits, max_bits = 6, 8
        elif self.streak < 4:
            min_bits, max_bits = 9, 12
        else:
            min_bits, max_bits = 13, 16

        self.dividers.clear()
        self.is_sliced = False
        self.clear_inputs()
        self.lbl_status.config(text="")

        if self.mode == "decode":
            bit_len = random.randint(min_bits, max_bits)
            num = random.randint(2**(bit_len - 1), 2**bit_len - 1)
            self.bits = bin(num)[2:]
            
            self.bar_w = 46 if len(self.bits) <= 12 else 38
            self.lbl_task.config(text=f"2  →  {self.base}")
            self.btn_action.config(text="Нарезать штрихкод", bg="#1976d2")
            self.draw_decode_barcode()

        else:
            # Обратный режим: генерируем ровное число групп (2, 3 или 4 цифры)
            num_groups = 2 if self.streak < 3 else (3 if self.streak < 5 else 4)
            total_bits = num_groups * self.group_size
            num = random.randint(2**(total_bits - self.group_size), 2**total_bits - 1)
            
            self.bits = bin(num)[2:].zfill(total_bits)
            self.target_code = format(num, 'o' if self.base == 8 else 'X')
            self.user_bits = ["0"] * total_bits

            self.bar_w = 46 if total_bits <= 12 else 38
            sub_base = "₈" if self.base == 8 else "₁₆"
            self.lbl_task.config(text=f"{self.target_code}{sub_base}  →  2")
            self.btn_action.config(text="Пробить штрихкод", bg="#2e7d32")
            self.draw_encode_barcode()

    def get_start_x(self, total_bars):
        return (860 - total_bars * self.bar_w) // 2

    # --- ОТРИСОВКА ДЛЯ ПРЯМОГО РЕЖИМА (2 -> 8/16) ---
    def draw_decode_barcode(self, ghost_zeros=0):
        self.canvas.delete("all")
        full_bits = ("0" * ghost_zeros) + self.bits
        n = len(full_bits)
        start_x = self.get_start_x(n)

        for i, bit in enumerate(full_bits):
            x1 = start_x + i * self.bar_w
            x2 = x1 + self.bar_w
            is_ghost = i < ghost_zeros

            fill_color = "#e0e0e0" if is_ghost else ("#212121" if bit == "1" else "#ffffff")
            outline_color = "#bdbdbd" if is_ghost else "#9e9e9e"
            text_color = "#757575" if is_ghost else "#000000"

            self.canvas.create_rectangle(
                x1 + 2, self.start_y, x2 - 2, self.start_y + self.bar_h,
                fill=fill_color, outline=outline_color, width=2
            )
            self.canvas.create_text(
                (x1 + x2) // 2, self.start_y + self.bar_h + 18,
                text=bit, font=("Consolas", 13, "bold"), fill=text_color
            )

        line_color = "#2e7d32" if self.is_sliced else "#d32f2f"
        dash_style = () if self.is_sliced else (6, 4)

        for div_idx in self.dividers:
            lx = start_x + (div_idx + ghost_zeros) * self.bar_w
            self.canvas.create_line(
                lx, self.start_y - 12, lx, self.start_y + self.bar_h + 12,
                fill=line_color, width=3, dash=dash_style
            )

    # --- ОТРИСОВКА ДЛЯ ОБРАТНОГО РЕЖИМА (8/16 -> 2) ---
    def draw_encode_barcode(self):
        self.canvas.delete("all")
        n = len(self.user_bits)
        start_x = self.get_start_x(n)

        # Подписываем цифры исходного кода над группами полосок
        for g_idx, digit in enumerate(self.target_code):
            gx1 = start_x + (g_idx * self.group_size) * self.bar_w
            gx2 = gx1 + self.group_size * self.bar_w
            self.canvas.create_text(
                (gx1 + gx2) // 2, self.start_y - 25,
                text=digit, font=("Arial", 18, "bold"),
                fill="#1565c0" if self.base == 8 else "#6a1b9a"
            )

        # Рисуем интерактивные полоски
        for i, bit in enumerate(self.user_bits):
            x1 = start_x + i * self.bar_w
            x2 = x1 + self.bar_w
            fill_color = "#212121" if bit == "1" else "#ffffff"

            self.canvas.create_rectangle(
                x1 + 2, self.start_y, x2 - 2, self.start_y + self.bar_h,
                fill=fill_color, outline="#9e9e9e", width=2
            )
            self.canvas.create_text(
                (x1 + x2) // 2, self.start_y + self.bar_h + 18,
                text=bit, font=("Consolas", 13, "bold"), fill="#000000"
            )

        # Статичные разделители групп
        for g_idx in range(1, len(self.target_code)):
            lx = start_x + (g_idx * self.group_size) * self.bar_w
            self.canvas.create_line(
                lx, self.start_y - 12, lx, self.start_y + self.bar_h + 12,
                fill="#757575", width=2, dash=(4, 4)
            )

    def on_canvas_click(self, event):
        if self.mode == "decode":
            if self.is_sliced:
                return
            n = len(self.bits)
            start_x = self.get_start_x(n)
            for i in range(1, n):
                border_x = start_x + i * self.bar_w
                if abs(event.x - border_x) <= 14:
                    if i in self.dividers:
                        self.dividers.remove(i)
                    else:
                        self.dividers.add(i)
                    self.draw_decode_barcode()
                    break
        else:
            # Обратный режим: клик по самой полоске инвертирует бит
            n = len(self.user_bits)
            start_x = self.get_start_x(n)
            if self.start_y <= event.y <= self.start_y + self.bar_h:
                idx = (event.x - start_x) // self.bar_w
                if 0 <= idx < n:
                    self.user_bits[idx] = "1" if self.user_bits[idx] == "0" else "0"
                    self.draw_encode_barcode()

    def get_chunks(self):
        sorted_divs = [0] + sorted(list(self.dividers)) + [len(self.bits)]
        return [self.bits[sorted_divs[i]:sorted_divs[i+1]] for i in range(len(sorted_divs) - 1)]

    def check_step(self):
        if self.mode == "decode":
            if not self.is_sliced:
                self.validate_slicing()
            else:
                self.validate_decoding()
        else:
            self.validate_encoding()

    def validate_slicing(self):
        chunks = self.get_chunks()
        all_right_valid = all(len(c) == self.group_size for c in chunks[1:])
        left_valid = 1 <= len(chunks[0]) <= self.group_size
        if all_right_valid and left_valid:
            self.is_sliced = True
            self.lbl_status.config(text="")
            ghost_zeros = (self.group_size - len(chunks[0])) % self.group_size
            self.draw_decode_barcode(ghost_zeros=ghost_zeros)
            self.create_input_boxes(chunks)
            self.btn_action.config(text="Пробить чек", bg="#2e7d32")
        else:
            self.streak = 0
            self.update_stats_ui()
            if len(chunks[-1]) != self.group_size:
                self.lbl_status.config(text="Ошибка: разбиение идет справа налево", fg="#d32f2f")
            else:
                self.lbl_status.config(text=f"Ошибка: размер блока должен быть {self.group_size}", fg="#d32f2f")

    def clear_inputs(self):
        for widget in self.input_frame.winfo_children():
            widget.destroy()
        self.entries.clear()

    def create_input_boxes(self, chunks):
        self.clear_inputs()
        for chunk in chunks:
            entry = tk.Entry(self.input_frame, width=3, font=("Arial", 18, "bold"), justify="center")
            entry.pack(side=tk.LEFT, padx=10)
            self.entries.append((entry, chunk))
        if self.entries:
            self.entries[0][0].focus()

    def validate_decoding(self):
        all_correct = True
        for entry, chunk in self.entries:
            user_val = entry.get().strip().upper()
            correct_val = format(int(chunk, 2), 'X')
            if user_val == correct_val:
                entry.config(bg="#c8e6c9")
            else:
                entry.config(bg="#ffcdd2")
                all_correct = False

        if all_correct:
            self.handle_win()
        else:
            self.streak = 0
            self.update_stats_ui()
            self.lbl_status.config(text="Ошибка в значении блока", fg="#d32f2f")

    def validate_encoding(self):
        user_str = "".join(self.user_bits)
        if user_str == self.bits:
            self.handle_win()
        else:
            self.streak = 0
            self.update_stats_ui()
            self.lbl_status.config(text="Штрихкод не совпадает с артикулом", fg="#d32f2f")

    def handle_win(self):
        self.score += 1
        self.streak += 1
        self.update_stats_ui()
        self.new_level()

if __name__ == "__main__":
    root = tk.Tk()
    game = BarcodeGame(root)
    root.mainloop()

