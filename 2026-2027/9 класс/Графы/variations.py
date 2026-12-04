import tkinter as tk
from tkinter import messagebox
import random
import math

# ============================================================
# Класс вершины
# ============================================================
class Vertex:
    POINT_RADIUS = 7
    LABEL_DX = 14
    LABEL_DY = -14

    def __init__(self, canvas, name, x, y, show_name=True):
        self.canvas = canvas
        self.name = name          # 'А', 'Б' ... или None (безымянная)
        self.x = x
        self.y = y
        self.show_name = show_name
        self.value = 0            # число путей (для проверки)

        r = self.POINT_RADIUS
        self.point_id = canvas.create_oval(
            x - r, y - r, x + r, y + r,
            fill="#1565c0", outline="#0d47a1", width=2
        )

        self.text_id = None
        if show_name and name:
            self.text_id = canvas.create_text(
                x + self.LABEL_DX, y + self.LABEL_DY,
                text=name, font=("Arial", 12, "bold"),
                fill="#212121", anchor="w"
            )

        # Текстовое поле для ввода числа (только у безымянных)
        self.entry = None
        self.entry_window = None

    def create_entry(self, default="0"):
        """Создаёт Entry рядом с вершиной"""
        if self.entry is not None:
            return
        self.entry = tk.Entry(self.canvas, width=4, font=("Arial", 11),
                              justify="center", bd=1, relief="solid")
        self.entry.insert(0, default)
        # Располагаем справа от точки
        self.entry_window = self.canvas.create_window(
            self.x + 18, self.y, window=self.entry, anchor="w"
        )

    def get_entry_value(self):
        if self.entry is None:
            return None
        try:
            return int(self.entry.get().strip())
        except ValueError:
            return None

    def set_error_style(self):
        self.canvas.itemconfig(self.point_id, fill="#ef9a9a", outline="#c62828", width=3)
        if self.entry:
            self.entry.config(bg="#ffcdd2", fg="#b71c1c")

    def set_correct_style(self):
        self.canvas.itemconfig(self.point_id, fill="#a5d6a7", outline="#2e7d32", width=2)
        if self.entry:
            self.entry.config(bg="#e8f5e9", fg="#1b5e20")

    def destroy(self):
        self.canvas.delete(self.point_id)
        if self.text_id:
            self.canvas.delete(self.text_id)
        if self.entry_window:
            self.canvas.delete(self.entry_window)
        if self.entry:
            self.entry.destroy()

# ============================================================
# Класс ориентированного ребра (со стрелкой)
# ============================================================
class Edge:
    def __init__(self, canvas, u_vertex, v_vertex):
        self.canvas = canvas
        self.u = u_vertex
        self.v = v_vertex

        # Основная линия
        self.line_id = canvas.create_line(
            u_vertex.x, u_vertex.y, v_vertex.x, v_vertex.y,
            fill="#455a64", width=2, arrow=tk.LAST, arrowshape=(10, 12, 5)
        )
        canvas.tag_lower(self.line_id)

    def destroy(self):
        self.canvas.delete(self.line_id)

# ============================================================
# Основное приложение
# ============================================================
class PathCountDemo:
    def __init__(self, root):
        self.root = root
        self.root.title("Демонстрация: ОГЭ №9 — Количество путей в ориентированном графе")
        self.root.geometry("1100x750")

        self.layers = []          # список списков имён вершин по слоям
        self.vertices = {}        # name -> Vertex
        self.edges = []           # список Edge
        self.adj = {}             # name -> list of to_names (исходящие)
        self.rev_adj = {}         # name -> list of from_names (входящие)
        self.start = None
        self.finish = None
        self.correct_paths = 0
        self.correct_values = {}  # name -> правильное число путей

        self.create_widgets()
        self.new_model()

    def create_widgets(self):
        top = tk.Frame(self.root)
        top.pack(fill=tk.X, padx=8, pady=6)

        tk.Label(top, text="Сложность:", font=("Arial", 10)).pack(side=tk.LEFT)

        self.complexity = tk.StringVar(value="Простой")
        for text in ("Простой", "Средний", "Сложный"):
            tk.Radiobutton(top, text=text, variable=self.complexity, value=text,
                           command=self.new_model).pack(side=tk.LEFT, padx=4)

        tk.Button(top, text="Новая модель", command=self.new_model,
                  bg="#1976d2", fg="white").pack(side=tk.LEFT, padx=20)
        tk.Button(top, text="Выход", command=self.root.destroy).pack(side=tk.RIGHT)

        # Инструкция
        self.info_label = tk.Label(self.root, text="", font=("Arial", 12),
                                   justify=tk.LEFT, pady=6)
        self.info_label.pack()

        # Канвас
        self.canvas = tk.Canvas(self.root, bg="white", width=1050, height=520,
                                highlightthickness=1, highlightbackground="#888")
        self.canvas.pack(padx=10, pady=5)

        # Нижняя панель
        bottom = tk.Frame(self.root)
        bottom.pack(fill=tk.X, padx=15, pady=10)

        tk.Label(bottom, text="Количество путей:", font=("Arial", 12)).pack(side=tk.LEFT)
        self.answer_entry = tk.Entry(bottom, width=8, font=("Arial", 13))
        self.answer_entry.pack(side=tk.LEFT, padx=8)

        tk.Button(bottom, text="Проверить", command=self.check_answer,
                  bg="#4CAF50", fg="white", font=("Arial", 11, "bold")).pack(side=tk.LEFT, padx=12)

        self.status_label = tk.Label(bottom, text="", font=("Arial", 11))
        self.status_label.pack(side=tk.LEFT, padx=15)

    def get_complexity_params(self):
        c = self.complexity.get()
        if c == "Простой":
            return 5, 2          # было 4 → теперь 5 слоёв
        elif c == "Средний":
            return 5, 3
        else:  # Сложный
            return 6, 3

    def generate_graph(self):
        n_layers, max_in_layer = self.get_complexity_params()
        is_simple = self.complexity.get() == "Простой"
        is_hard = self.complexity.get() == "Сложный"

        self.layers = []
        letter_idx = 0

        def next_name():
            nonlocal letter_idx
            name = chr(ord('А') + letter_idx)
            letter_idx += 1
            return name

        # ---------- Слой 0 (старт) — всегда 1 город ----------
        start_name = next_name()
        self.layers.append([start_name])

        # ---------- Средние слои ----------
        for i in range(1, n_layers - 1):
            if is_hard:
                # На сложном чаще 3 города
                cnt = 3 if random.random() < 0.7 else 2
            else:
                cnt = random.randint(2, max_in_layer)
            layer = [next_name() for _ in range(cnt)]
            self.layers.append(layer)

        # ---------- Последний слой (финиш) ----------
        if is_simple:
            # На простом уровне оставляем возможность 1 города
            finish_cnt = 1 if random.random() < 0.45 else 2
        else:
            # Средний и сложный — обязательно больше 1
            finish_cnt = 2 if random.random() < 0.6 else 3
            finish_cnt = min(finish_cnt, max_in_layer)

        last_layer = [next_name() for _ in range(finish_cnt)]
        self.layers.append(last_layer)

        all_names = [name for layer in self.layers for name in layer]
        self.adj = {name: [] for name in all_names}
        self.rev_adj = {name: [] for name in all_names}

        # ---------- Рёбра между соседними слоями ----------
        for i in range(n_layers - 1):
            left = self.layers[i]
            right = self.layers[i + 1]

            for u in left:
                k = random.randint(1, min(2, len(right)))
                targets = random.sample(right, k=k)
                for v in targets:
                    if v not in self.adj[u]:
                        self.adj[u].append(v)
                        self.rev_adj[v].append(u)

            # Гарантируем, что у каждой правой вершины есть хотя бы одно входящее
            for v in right:
                if not self.rev_adj[v]:
                    u = random.choice(left)
                    self.adj[u].append(v)
                    self.rev_adj[v].append(u)

        # ---------- Рёбра внутри средних слоёв (редко) ----------
        for i in range(1, n_layers - 1):
            layer = self.layers[i]
            if len(layer) >= 2 and random.random() < 0.4:
                a, b = random.sample(layer, 2)
                if random.random() < 0.5:
                    self.adj[a].append(b)
                    self.rev_adj[b].append(a)
                else:
                    self.adj[b].append(a)
                    self.rev_adj[a].append(b)

        self.start = self.layers[0][0]
        self.finish = random.choice(self.layers[-1])

        # ---------- Подсчёт путей (с учётом рёбер внутри слоя) ----------
        self.correct_values = {name: 0 for name in all_names}
        self.correct_values[self.start] = 1

        for layer_idx, layer in enumerate(self.layers):
            # 1. Сначала собираем только внутренние рёбра этого слоя
            internal_adj = {u: [] for u in layer}
            in_degree = {u: 0 for u in layer}

            for u in layer:
                for v in self.adj[u]:
                    if v in internal_adj:          # v тоже из этого слоя
                        internal_adj[u].append(v)
                        in_degree[v] += 1

            # 2. Топологический порядок внутри слоя (Kahns algorithm)
            from collections import deque
            queue = deque([u for u in layer if in_degree[u] == 0])
            order = []

            while queue:
                u = queue.popleft()
                order.append(u)
                for v in internal_adj[u]:
                    in_degree[v] -= 1
                    if in_degree[v] == 0:
                        queue.append(v)

            # На всякий случай (если вдруг цикл — не должно быть)
            if len(order) != len(layer):
                # добавляем оставшиеся в произвольном порядке
                for u in layer:
                    if u not in order:
                        order.append(u)

            # 3. Считаем пути в правильном порядке
            for u in order:
                for v in self.adj[u]:
                    self.correct_values[v] += self.correct_values[u]

        self.correct_paths = self.correct_values[self.finish]

        if self.correct_paths == 0:
            return self.generate_graph()

    def draw_graph(self):
        self.canvas.delete("all")
        self.vertices.clear()
        self.edges.clear()

        width = 1050
        height = 520
        n_layers = len(self.layers)

        margin_x = 80
        usable_width = width - 2 * margin_x
        layer_gap = usable_width / (n_layers - 1) if n_layers > 1 else 0

        # Координаты слоёв
        positions = {}  # name -> (x, y)

        for i, layer in enumerate(self.layers):
            x = margin_x + i * layer_gap
            n = len(layer)
            if n == 1:
                ys = [height // 2]
            else:
                gap = 120 if n == 2 else 90
                start_y = height // 2 - (n - 1) * gap / 2
                ys = [start_y + j * gap for j in range(n)]

            for name, y in zip(layer, ys):
                positions[name] = (x, y)

        # Создаём вершины
        for name, (x, y) in positions.items():
            is_named = (name == self.start or name == self.finish)
            v = Vertex(self.canvas, name if is_named else None, x, y, show_name=is_named)
            self.vertices[name] = v

            # У безымянных создаём поле ввода
            if not is_named:
                v.create_entry("0")
            else:
                # У старта можно сразу показать 1 (по желанию)
                if name == self.start:
                    # небольшое текстовое "1" рядом
                    self.canvas.create_text(x + 18, y, text="1",
                                            font=("Arial", 12, "bold"), fill="#2e7d32", anchor="w")

        # Создаём рёбра
        for u, targets in self.adj.items():
            for v in targets:
                edge = Edge(self.canvas, self.vertices[u], self.vertices[v])
                self.edges.append(edge)

        # Подписи слоёв (опционально)
        for i in range(n_layers):
            x = margin_x + i * layer_gap
            self.canvas.create_text(x, 25, text=f"Слой {i+1}",
                                    font=("Arial", 9), fill="#90a4ae")

    def new_model(self):
        self.generate_graph()
        self.draw_graph()
        self.answer_entry.delete(0, tk.END)
        self.status_label.config(text="")
        self.info_label.config(
            text=f"Сколько различных путей существует из города {self.start} в город {self.finish}?\n"
                 f"Заполните числа у промежуточных вершин (сколько путей в них приходит) и введите ответ."
        )

    def check_answer(self):
        # Проверяем поля вершин
        errors = 0
        vertex_errors = []

        for name, v in self.vertices.items():
            if name == self.start or name == self.finish:
                continue  # именованные не проверяем по полям

            user_val = v.get_entry_value()
            correct = self.correct_values[name]

            if user_val is None or user_val != correct:
                errors += 1
                vertex_errors.append(name)
                v.set_error_style()
            else:
                v.set_correct_style()

        # Проверяем финальный ответ
        try:
            user_ans = int(self.answer_entry.get().strip())
        except ValueError:
            messagebox.showerror("Ошибка", "Введите целое число — количество путей")
            return

        answer_correct = (user_ans == self.correct_paths)

        if not answer_correct:
            errors += 1

        # Подсветка финиша
        finish_v = self.vertices[self.finish]
        if answer_correct:
            finish_v.set_correct_style()
        else:
            finish_v.set_error_style()

        # Сообщение
        msg = []
        if answer_correct:
            msg.append(f"✓ Количество путей верное: {self.correct_paths}")
        else:
            msg.append(f"✗ Количество путей неверное. Правильный ответ: {self.correct_paths}")

        if vertex_errors:
            msg.append(f"\nОшибки в числах у вершин: {len(vertex_errors)}")
        else:
            msg.append("\nВсе промежуточные числа заполнены верно.")

        if errors == 0:
            msg.append("\nОтлично! Всё правильно.")
            self.status_label.config(text="Всё верно!", fg="green")
        else:
            msg.append(f"\nВсего ошибок: {errors}")
            self.status_label.config(text=f"Ошибок: {errors}", fg="red")

        # Показываем правильные значения при ошибках
        if errors > 0:
            details = "\nПравильные значения:"
            for name in self.correct_values:
                if name != self.start:
                    details += f"\n  {name if name in (self.start, self.finish) else '•'}: {self.correct_values[name]}"
            # Более аккуратно:
            details = "\nПравильные числа путей в вершинах:"
            for layer in self.layers:
                for name in layer:
                    if name == self.start:
                        continue
                    details += f"\n  {name}: {self.correct_values[name]}"
            msg.append(details)

        messagebox.showinfo("Результат проверки", "\n".join(msg))

        if messagebox.askyesno("Продолжить?", "Создать новую модель?"):
            self.new_model()

# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = PathCountDemo(root)
    root.mainloop()
