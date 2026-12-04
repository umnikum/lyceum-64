import tkinter as tk
from tkinter import simpledialog, messagebox
import random
import math
import heapq
import time

# ============================================================
# Класс вершины
# ============================================================
class Vertex:
    """Вершина графа: точка + текстовая метка"""

    POINT_RADIUS = 6
    LABEL_DX = 12
    LABEL_DY = -12

    def __init__(self, canvas, name, x, y):
        self.canvas = canvas
        self.name = name
        self.x = x
        self.y = y
        self.selected = False

        r = self.POINT_RADIUS
        self.point_id = canvas.create_oval(
            x - r, y - r, x + r, y + r,
            fill="#1565c0", outline="#0d47a1", width=1, tags=("vertex_point",)
        )

        self.text_id = canvas.create_text(
            x + self.LABEL_DX, y + self.LABEL_DY,
            text=name, font=("Arial", 11, "bold"),
            fill="#212121", anchor="w", tags=("vertex_label",)
        )

    def hit_point(self, px, py, extra=4):
        r = self.POINT_RADIUS + extra
        return (px - self.x) ** 2 + (py - self.y) ** 2 <= r ** 2

    def hit_label(self, px, py):
        coords = self.canvas.coords(self.text_id)
        if not coords:
            return False
        tx, ty = coords[0], coords[1]
        return abs(px - tx) < 22 and abs(py - ty) < 14

    def set_selected(self, value: bool):
        self.selected = value
        if value:
            self.canvas.itemconfig(self.point_id, fill="#ff9800", outline="#e65100", width=2)
        else:
            self.canvas.itemconfig(self.point_id, fill="#1565c0", outline="#0d47a1", width=1)

    def set_error_style(self):
        self.canvas.itemconfig(self.point_id, fill="#ef9a9a", outline="#c62828", width=2)
        self.canvas.itemconfig(self.text_id, fill="#c62828")

    def set_missing_style(self):
        self.canvas.itemconfig(self.point_id, fill="#ef9a9a", outline="#c62828", width=2, dash=(3, 2))
        self.canvas.itemconfig(self.text_id, fill="#c62828")

    def move_to(self, new_x, new_y):
        dx = new_x - self.x
        dy = new_y - self.y
        self.x = new_x
        self.y = new_y
        self.canvas.move(self.point_id, dx, dy)
        self.canvas.move(self.text_id, dx, dy)

    def rename(self, new_name):
        self.name = new_name
        self.canvas.itemconfig(self.text_id, text=new_name)

    def destroy(self):
        self.canvas.delete(self.point_id)
        self.canvas.delete(self.text_id)

# ============================================================
# Класс ребра
# ============================================================
class Edge:
    """Ребро графа: линия + текстовая метка длины"""

    def __init__(self, canvas, u, v, weight=1):
        self.canvas = canvas
        self.u = u
        self.v = v
        self.weight = weight
        self.line_id = None
        self.text_id = None

    def set_ids(self, line_id, text_id):
        self.line_id = line_id
        self.text_id = text_id

    def hit_text(self, px, py):
        if self.text_id is None:
            return False
        coords = self.canvas.coords(self.text_id)
        if not coords:
            return False
        tx, ty = coords[0], coords[1]
        return abs(px - tx) < 18 and abs(py - ty) < 14

    def hit_line(self, px, py, threshold=6):
        if self.line_id is None:
            return False
        coords = self.canvas.coords(self.line_id)
        if len(coords) < 4:
            return False
        x1, y1, x2, y2 = coords
        return self._point_near_segment(px, py, x1, y1, x2, y2, threshold)

    @staticmethod
    def _point_near_segment(px, py, x1, y1, x2, y2, threshold):
        dx, dy = x2 - x1, y2 - y1
        length_sq = dx * dx + dy * dy
        if length_sq == 0:
            return (px - x1) ** 2 + (py - y1) ** 2 <= threshold ** 2
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / length_sq))
        proj_x = x1 + t * dx
        proj_y = y1 + t * dy
        return (px - proj_x) ** 2 + (py - proj_y) ** 2 <= threshold ** 2

    def set_weight(self, new_weight):
        self.weight = new_weight
        if self.text_id:
            self.canvas.itemconfig(self.text_id, text=str(new_weight))

    def set_error_style(self, dashed=False):
        dash = (5, 3) if dashed else ()
        self.canvas.itemconfig(self.line_id, fill="#c62828", width=3, dash=dash)
        self.canvas.itemconfig(self.text_id, fill="#c62828")

    def destroy(self):
        if self.line_id:
            self.canvas.delete(self.line_id)
        if self.text_id:
            self.canvas.delete(self.text_id)

# ============================================================
# Основное приложение
# ============================================================
class GraphDemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Демонстрация: Графы (ОГЭ №4) — Кратчайший путь")
        self.root.geometry("1250x820")

        self.min_weight = 1
        self.max_weight = 9

        self.cities = []
        self.adj = {}
        self.start = None
        self.end = None
        self.correct_distance = None

        # name -> Vertex
        self.vertices = {}
        # frozenset({u, v}) -> Edge
        self.edges = {}

        self.selected_name = None

        self.drag = {
            "name": None,
            "start_x": 0,
            "start_y": 0,
            "press_time": 0,
            "moved": False,
            "is_label": False,
            "edge_key": None
        }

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
        tk.Button(top, text="Выход", command=self.root.destroy).pack(side=tk.RIGHT, padx=5)

        main = tk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Левая панель — таблица
        left = tk.Frame(main, width=430)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left.pack_propagate(False)

        tk.Label(left, text="Таблица связности городов", font=("Arial", 12, "bold")).pack(pady=5)
        self.table_frame = tk.Frame(left)
        self.table_frame.pack(fill=tk.BOTH, expand=True)

        self.info_label = tk.Label(left, text="", font=("Arial", 11),
                                   justify=tk.LEFT, wraplength=410)
        self.info_label.pack(pady=12, anchor="w")

        # Правая панель — канвас
        right = tk.Frame(main)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(right,
                 text="ЛКМ по точке — выделить/соединить • Долгое нажатие — перетащить • "
                      "ЛКМ по названию — переименовать • ЛКМ по длине/ребру — изменить длину • "
                      "ПКМ — удалить вершину или ребро",
                 font=("Arial", 9), fg="#555").pack()

        self.canvas = tk.Canvas(right, bg="white", width=720, height=560,
                                highlightthickness=1, highlightbackground="#888")
        self.canvas.pack(fill=tk.BOTH, expand=True, pady=5)

        self.canvas.bind("<ButtonPress-1>", self.on_left_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_release)
        self.canvas.bind("<Button-3>", self.on_right_click)
        self.root.bind("<Escape>", lambda e: self.clear_selection())

        # Нижняя панель
        bottom = tk.Frame(self.root)
        bottom.pack(fill=tk.X, padx=10, pady=8)

        tk.Label(bottom, text="Кратчайший путь (число):", font=("Arial", 11)).pack(side=tk.LEFT)
        self.answer_entry = tk.Entry(bottom, width=10, font=("Arial", 12))
        self.answer_entry.pack(side=tk.LEFT, padx=8)
        tk.Button(bottom, text="ОК / Проверить", command=self.check_answer,
                  bg="#4CAF50", fg="white", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=10)

        self.status_label = tk.Label(bottom, text="", font=("Arial", 10))
        self.status_label.pack(side=tk.LEFT, padx=15)

    def get_complexity_params(self):
        c = self.complexity.get()
        if c == "Простой":
            return 6, 0.30
        elif c == "Средний":
            return 8, 0.32
        else:
            return 10, 0.42

    def generate_graph(self):
        n, dens = self.get_complexity_params()
        letters = [chr(ord('А') + i) for i in range(n)]
        self.cities = letters[:]

        parent = list(range(n))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        possible = [(i, j) for i in range(n) for j in range(i + 1, n)]
        random.shuffle(possible)

        edges = []
        for i, j in possible:
            if find(i) != find(j):
                parent[find(i)] = find(j)
                w = random.randint(self.min_weight, self.max_weight)
                edges.append((letters[i], letters[j], w))
                if len(edges) >= n - 1:
                    break

        used = {(min(u, v), max(u, v)) for u, v, _ in edges}
        remaining = [p for p in possible
                     if (letters[p[0]], letters[p[1]]) not in used
                     and (letters[p[1]], letters[p[0]]) not in used]
        random.shuffle(remaining)

        target = max(n - 1, int(len(possible) * dens))
        for i, j in remaining:
            if len(edges) >= target:
                break
            w = random.randint(self.min_weight, self.max_weight)
            edges.append((letters[i], letters[j], w))

        self.adj = {c: {} for c in letters}
        for u, v, w in edges:
            self.adj[u][v] = w
            self.adj[v][u] = w

        self.start, self.end = random.sample(letters, 2)
        self.correct_distance = self.dijkstra(self.start, self.end)
        if self.correct_distance is None:
            return self.generate_graph()

    def dijkstra(self, start, end):
        dist = {c: float('inf') for c in self.cities}
        dist[start] = 0
        pq = [(0, start)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            if u == end:
                return d
            for v, w in self.adj[u].items():
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
        return None

    def show_table(self):
        for w in self.table_frame.winfo_children():
            w.destroy()

        tk.Label(self.table_frame, text="", width=4, relief="ridge").grid(row=0, column=0)
        for j, c in enumerate(self.cities):
            tk.Label(self.table_frame, text=c, width=4, relief="ridge",
                     bg="#e0e0e0", font=("Arial", 10, "bold")).grid(row=0, column=j + 1)

        for i, u in enumerate(self.cities):
            tk.Label(self.table_frame, text=u, width=4, relief="ridge",
                     bg="#e0e0e0", font=("Arial", 10, "bold")).grid(row=i + 1, column=0)
            for j, v in enumerate(self.cities):
                val = "—" if u == v else self.adj[u].get(v, "")
                bg = "#fff" if val in ("", "—") else "#e8f5e9"
                tk.Label(self.table_frame, text=str(val), width=4,
                         relief="ridge", bg=bg).grid(row=i + 1, column=j + 1)

        self.info_label.config(
            text=f"Найдите длину кратчайшего пути\nиз города {self.start} в город {self.end}.\n\n"
                 f"Постройте граф по таблице и введите ответ."
        )

    def new_model(self):
        self.generate_graph()
        self.show_table()
        self.clear_student()
        self.answer_entry.delete(0, tk.END)
        self.status_label.config(text="")
        self.selected_name = None

    def clear_student(self):
        self.canvas.delete("all")
        self.vertices.clear()
        self.edges.clear()
        self.selected_name = None
        self.drag["name"] = None
        self.drag["edge_key"] = None

    def get_next_city_name(self):
        for c in self.cities:
            if c not in self.vertices:
                return c
        idx = 0
        while True:
            name = chr(ord('А') + idx)
            if name not in self.vertices:
                return name
            idx += 1

    # ---------- Поиск ----------
    def find_vertex_by_point(self, x, y):
        for name, v in self.vertices.items():
            if v.hit_point(x, y):
                return name
        return None

    def find_vertex_by_label(self, x, y):
        for name, v in self.vertices.items():
            if v.hit_label(x, y):
                return name
        return None

    def find_edge_at(self, x, y):
        # Сначала текст длины
        for key, edge in self.edges.items():
            if edge.hit_text(x, y):
                return key
        # Потом линия
        for key, edge in self.edges.items():
            if edge.hit_line(x, y):
                return key
        return None

    # ---------- События мыши ----------
    def on_left_press(self, event):
        x, y = event.x, event.y
        self.drag = {
            "name": None,
            "start_x": x,
            "start_y": y,
            "press_time": time.time() * 1000,
            "moved": False,
            "is_label": False,
            "edge_key": None
        }

        # 1. Точка вершины (высший приоритет)
        name = self.find_vertex_by_point(x, y)
        if name:
            self.drag["name"] = name
            return

        # 2. Название вершины
        label_name = self.find_vertex_by_label(x, y)
        if label_name:
            self.drag["is_label"] = True
            self.rename_vertex(label_name)
            return

        # 3. Ребро (текст длины или линия)
        edge_key = self.find_edge_at(x, y)
        if edge_key:
            self.drag["edge_key"] = edge_key
            self.edit_edge_weight(edge_key)
            return

        # 4. Пустое место → новая вершина
        if self.selected_name is None:
            new_name = self.get_next_city_name()
            self.add_vertex(new_name, x, y)

    def on_drag(self, event):
        name = self.drag.get("name")
        if not name or name not in self.vertices:
            return

        dx = event.x - self.drag["start_x"]
        dy = event.y - self.drag["start_y"]

        if abs(dx) > 4 or abs(dy) > 4:
            self.drag["moved"] = True

        if self.drag["moved"]:
            v = self.vertices[name]
            new_x = v.x + dx
            new_y = v.y + dy
            v.move_to(new_x, new_y)

            self.drag["start_x"] = event.x
            self.drag["start_y"] = event.y
            self.redraw_edges_for_vertex(name)

    def on_left_release(self, event):
        if self.drag.get("is_label") or self.drag.get("edge_key"):
            self.drag["name"] = None
            return

        name = self.drag.get("name")
        if not name:
            return

        if not self.drag.get("moved", False):
            if self.selected_name == name:
                self.clear_selection()
            elif self.selected_name is None:
                self.select_vertex(name)
            else:
                self.create_edge(self.selected_name, name)
                self.clear_selection()

        self.drag["name"] = None
        self.drag["moved"] = False

    def on_right_click(self, event):
        x, y = event.x, event.y

        # Сначала вершина
        name = self.find_vertex_by_point(x, y) or self.find_vertex_by_label(x, y)
        if name:
            self.delete_vertex(name)
            return

        # Потом ребро
        edge_key = self.find_edge_at(x, y)
        if edge_key:
            self.delete_edge(edge_key)

    # ---------- Работа с вершинами и рёбрами ----------
    def add_vertex(self, name, x, y):
        v = Vertex(self.canvas, name, x, y)
        self.vertices[name] = v

    def select_vertex(self, name):
        self.clear_selection()
        self.selected_name = name
        self.vertices[name].set_selected(True)

    def clear_selection(self):
        if self.selected_name and self.selected_name in self.vertices:
            self.vertices[self.selected_name].set_selected(False)
        self.selected_name = None

    def rename_vertex(self, old_name):
        new_name = simpledialog.askstring(
            "Переименовать", f"Новое имя для «{old_name}»:",
            initialvalue=old_name
        )
        if not new_name or new_name == old_name:
            return
        if new_name in self.vertices:
            messagebox.showwarning("Ошибка", "Такое имя уже существует")
            return

        v = self.vertices.pop(old_name)
        v.rename(new_name)
        self.vertices[new_name] = v

        new_edges = {}
        for key, edge in self.edges.items():
            if old_name in key:
                other = next(iter(key - {old_name}))
                new_key = frozenset({new_name, other})
                edge.u, edge.v = new_name, other
                new_edges[new_key] = edge
            else:
                new_edges[key] = edge
        self.edges = new_edges

        if self.selected_name == old_name:
            self.selected_name = new_name

    def delete_vertex(self, name):
        if name not in self.vertices:
            return

        to_delete = [key for key in self.edges if name in key]
        for key in to_delete:
            self.delete_edge(key)

        self.vertices[name].destroy()
        del self.vertices[name]

        if self.selected_name == name:
            self.selected_name = None

    def create_edge(self, u, v, weight=1):
        if u == v:
            return
        key = frozenset({u, v})
        if key in self.edges:
            return

        vu = self.vertices[u]
        vv = self.vertices[v]

        line = self.canvas.create_line(vu.x, vu.y, vv.x, vv.y,
                                       fill="#546e7a", width=2)
        self.canvas.tag_lower(line)

        mx, my = (vu.x + vv.x) / 2, (vu.y + vv.y) / 2
        dx, dy = vv.y - vu.y, vu.x - vv.x
        length = math.hypot(dx, dy) or 1
        offset = 14
        tx = mx + dx / length * offset
        ty = my + dy / length * offset

        text = self.canvas.create_text(tx, ty, text=str(weight),
                                       font=("Arial", 10, "bold"), fill="#c62828")

        edge = Edge(self.canvas, u, v, weight)
        edge.set_ids(line, text)
        self.edges[key] = edge

    def edit_edge_weight(self, key):
        edge = self.edges.get(key)
        if not edge:
            return
        new_w = simpledialog.askinteger("Длина ребра", "Введите длину ребра:",
                                        initialvalue=edge.weight, minvalue=1, maxvalue=99)
        if new_w is None:
            return
        edge.set_weight(new_w)

    def delete_edge(self, key):
        edge = self.edges.pop(key, None)
        if edge:
            edge.destroy()

    def redraw_edges_for_vertex(self, name):
        for key, edge in self.edges.items():
            if name not in key:
                continue
            u, v = edge.u, edge.v
            if u not in self.vertices or v not in self.vertices:
                continue
            vu = self.vertices[u]
            vv = self.vertices[v]
            self.canvas.coords(edge.line_id, vu.x, vu.y, vv.x, vv.y)

            mx, my = (vu.x + vv.x) / 2, (vu.y + vv.y) / 2
            dx, dy = vv.y - vu.y, vu.x - vv.x
            length = math.hypot(dx, dy) or 1
            offset = 14
            tx = mx + dx / length * offset
            ty = my + dy / length * offset
            self.canvas.coords(edge.text_id, tx, ty)

    # ---------- Проверка ----------
    def check_answer(self):
        try:
            user_ans = int(self.answer_entry.get().strip())
        except ValueError:
            messagebox.showerror("Ошибка", "Введите целое число — длину пути")
            return

        answer_correct = (user_ans == self.correct_distance)
        errors = 0
        missing_edges = []
        wrong_edges = []
        missing_vertices = []
        extra_vertices = []

        student_names = set(self.vertices.keys())
        true_names = set(self.cities)

        for name in student_names - true_names:
            extra_vertices.append(name)
            errors += 1
            self.vertices[name].set_error_style()

        for name in true_names - student_names:
            missing_vertices.append(name)
            errors += 1

        true_edges = {}
        for u in self.adj:
            for v, w in self.adj[u].items():
                if u < v:
                    true_edges[frozenset({u, v})] = w

        student_edge_dict = {k: edge.weight for k, edge in self.edges.items()}

        for key, w in true_edges.items():
            if key not in student_edge_dict:
                missing_edges.append((key, w))
                errors += 1
            elif student_edge_dict[key] != w:
                wrong_edges.append(key)
                errors += 1
                self.edges[key].set_error_style()

        for key in student_edge_dict:
            if key not in true_edges:
                wrong_edges.append(key)
                errors += 1
                self.edges[key].set_error_style(dashed=True)

        # Рисуем недостающие вершины
        for name in missing_vertices:
            neighbors = [v for v in self.adj[name] if v in self.vertices]
            if neighbors:
                base = self.vertices[neighbors[0]]
                angle = random.uniform(0, 2 * math.pi)
                px = base.x + 90 * math.cos(angle)
                py = base.y + 90 * math.sin(angle)
            else:
                px = random.randint(60, 660)
                py = random.randint(60, 500)

            v = Vertex(self.canvas, name, px, py)
            v.set_missing_style()
            self.vertices[name] = v

        # Недостающие рёбра
        for key, w in missing_edges:
            u, v = list(key)
            if u in self.vertices and v in self.vertices:
                vu = self.vertices[u]
                vv = self.vertices[v]
                line = self.canvas.create_line(vu.x, vu.y, vv.x, vv.y,
                                               fill="#c62828", width=2, dash=(6, 4))
                mx, my = (vu.x + vv.x) / 2, (vu.y + vv.y) / 2
                self.canvas.create_text(mx, my - 12, text=str(w),
                                        fill="#c62828", font=("Arial", 9, "bold"))

        # Итоговое сообщение
        msg = []
        if answer_correct:
            msg.append(f"✓ Ответ верный: {self.correct_distance}")
        else:
            msg.append(f"✗ Ответ неверный. Правильный: {self.correct_distance}")
            errors += 1

        if errors == 0:
            msg.append("\nГраф построен идеально! Отлично!")
            self.status_label.config(text="Всё верно!", fg="green")
        else:
            msg.append(f"\nНайдено ошибок: {errors}")
            if missing_vertices:
                msg.append(f"Не хватает вершин: {', '.join(missing_vertices)}")
            if extra_vertices:
                msg.append(f"Лишние вершины: {', '.join(extra_vertices)}")
            if missing_edges:
                msg.append(f"Не хватает рёбер: {len(missing_edges)}")
            if wrong_edges:
                msg.append(f"Лишние / с неверной длиной рёбра: {len(wrong_edges)}")
            self.status_label.config(text=f"Ошибок: {errors}", fg="red")

        messagebox.showinfo("Результат проверки", "\n".join(msg))

        if messagebox.askyesno("Продолжить?", "Создать новую модель?"):
            self.new_model()

# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = GraphDemoApp(root)
    root.mainloop()
