# -*- coding: utf-8 -*-
"""
Неравномерный (префиксный) код — бинарное дерево.
Интерактивный тренажёр, 9 класс.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import random
import string

# ============================================================
# Фразеологизмы для сложного уровня
# ============================================================
PHRASEOLOGISMS = [
    "БЕЗ ТРУДА НЕ ВЫЛОВИШЬ И РЫБКУ ИЗ ПРУДА",
    "ТИШЕ ЕДЕШЬ ДАЛЬШЕ БУДЕШЬ",
    "СЕМЬ РАЗ ОТМЕРЬ ОДИН РАЗ ОТРЕЖЬ",
    "НЕ ВСЁ ТО ЗОЛОТО ЧТО БЛЕСТИТ",
    "ВОЛКОВ БОЯТЬСЯ В ЛЕС НЕ ХОДИТЬ",
    "ЯБЛОКО ОТ ЯБЛОНИ НЕДАЛЕКО ПАДАЕТ",
    "ЛУЧШЕ ПОЗДНО ЧЕМ НИКОГДА",
    "ОДНА ГОЛОВА ХОРОШО А ДВЕ ЛУЧШЕ",
    "ДЕЛО МАСТЕРА БОИТСЯ",
    "КТО НЕ РАБОТАЕТ ТОТ НЕ ЕСТ",
    "УЧЕНЬЕ СВЕТ А НЕУЧЕНЬЕ ТЬМА",
    "СЛОВО НЕ ВОРОБЕЙ ВЫЛЕТИТ НЕ ПОЙМАЕШЬ",
    "НЕ РОЙ ЯМУ ДРУГОМУ САМ В НЕЁ ПОПАДЁШЬ",
    "СВОЯ РУБАШКА БЛИЖЕ К ТЕЛУ",
    "В ГОСТЯХ ХОРОШО А ДОМА ЛУЧШЕ",
    "РАБОТА НЕ ВОЛК В ЛЕС НЕ УБЕЖИТ",
    "МАЛ ЗОЛОТНИК ДА ДОРОГ",
    "НЕ ИМЕЙ СТО РУБЛЕЙ А ИМЕЙ СТО ДРУЗЕЙ",
    "БЕРЕГИ ПЛАТЬЕ СНОВУ А ЧЕСТЬ СМОЛОДУ",
    "ВЕК ЖИВИ ВЕК УЧИСЬ",
]

# ============================================================
# Узел дерева
# ============================================================
class TreeNode:
    RADIUS = 16

    def __init__(self, canvas, x, y, code="", parent=None, bit_from_parent=None):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.code = code
        self.parent = parent
        self.bit_from_parent = bit_from_parent  # '0' / '1'
        self.left = None
        self.right = None
        self.symbol = None

        self.oval_id = None
        self.text_id = None
        self.code_text_id = None
        self.edge_id = None
        self.edge_label_id = None
        self.draw()

    @property
    def is_leaf(self):
        return self.left is None and self.right is None

    def draw(self):
        r = self.RADIUS
        fill = "#90caf9"
        outline = "#1565c0"
        if self.symbol is not None:
            fill = "#a5d6a7"
            outline = "#2e7d32"

        for item in (self.oval_id, self.text_id, self.code_text_id):
            if item:
                self.canvas.delete(item)

        self.oval_id = self.canvas.create_oval(
            self.x - r, self.y - r, self.x + r, self.y + r,
            fill=fill, outline=outline, width=2, tags=("node",)
        )
        label = self.symbol if self.symbol is not None else ""
        self.text_id = self.canvas.create_text(
            self.x, self.y, text=label, font=("Arial", 11, "bold"),
            fill="#212121", tags=("node",)
        )
        if self.is_leaf and self.code:
            self.code_text_id = self.canvas.create_text(
                self.x, self.y + r + 12, text=self.code,
                font=("Arial", 9), fill="#455a64", tags=("node",)
            )
        if self.parent:
            self.update_edge()

    def update_edge(self):
        if not self.parent:
            return
        if self.edge_id:
            self.canvas.delete(self.edge_id)
        if self.edge_label_id:
            self.canvas.delete(self.edge_label_id)

        self.edge_id = self.canvas.create_line(
            self.parent.x, self.parent.y + self.RADIUS,
            self.x, self.y - self.RADIUS,
            fill="#455a64", width=2, tags=("edge",)
        )
        self.canvas.tag_lower(self.edge_id)
        mx = (self.parent.x + self.x) / 2
        my = (self.parent.y + self.y) / 2
        self.edge_label_id = self.canvas.create_text(
            mx, my - 8, text=self.bit_from_parent or "",
            font=("Arial", 10, "bold"), fill="#0d47a1", tags=("edge",)
        )

    def destroy_visual(self):
        for item in (self.oval_id, self.text_id, self.code_text_id,
                     self.edge_id, self.edge_label_id):
            if item:
                try:
                    self.canvas.delete(item)
                except tk.TclError:
                    pass

    def destroy_subtree(self):
        if self.left:
            self.left.destroy_subtree()
        if self.right:
            self.right.destroy_subtree()
        self.destroy_visual()

# ============================================================
# Генератор префиксных кодов (условие Фано)
# ============================================================
def generate_prefix_codes(symbols, min_depth=1, max_depth=5):
    """
    Строит случайное бинарное дерево и назначает символы листьям.
    Коды префиксные по построению (условие Фано выполняется).
    """
    symbols = list(symbols)
    random.shuffle(symbols)
    n = len(symbols)
    if n == 0:
        return {}

    # Случайное полное назначение листьев через очередь «свободных» узлов
    # Представление: список путей (строк), которые являются листьями
    leaves = [""]  # начинаем с корня как потенциального листа

    while len(leaves) < n:
        # выбираем лист, который можно разбить (глубина < max_depth)
        candidates = [i for i, c in enumerate(leaves) if len(c) < max_depth]
        if not candidates:
            # вынужденно увеличиваем max
            candidates = list(range(len(leaves)))
        idx = random.choice(candidates)
        code = leaves.pop(idx)
        leaves.append(code + "0")
        leaves.append(code + "1")

    # если листьев больше, чем символов — объединяем лишние (редко)
    while len(leaves) > n:
        # склеиваем два случайных листа с общим родителем, если возможно,
        # иначе просто отбрасываем самый длинный (не назначаем символ)
        leaves.sort(key=len, reverse=True)
        leaves.pop(0)

    # иногда укорачиваем часть листьев до min_depth (уже соблюдено разбиением)
    random.shuffle(leaves)
    codes = {}
    for sym, code in zip(symbols, leaves[:n]):
        codes[sym] = code if code else "0"  # корень не оставляем пустым кодом без нужды
    # если кто-то получил "", заменяем
    for s, c in list(codes.items()):
        if c == "":
            codes[s] = "0"
            # конфликт? проверим
    # финальная проверка префиксности
    code_list = list(codes.values())
    for i, c1 in enumerate(code_list):
        for j, c2 in enumerate(code_list):
            if i != j and (c1.startswith(c2) or c2.startswith(c1)):
                # пересобрать
                return generate_prefix_codes(symbols, min_depth, max_depth)
    return codes

def inject_error(codes):
    """Вносит одну ошибку: меняет код случайного символа на некорректный."""
    if len(codes) < 2:
        return codes, None, None
    codes = dict(codes)
    sym = random.choice(list(codes.keys()))
    old = codes[sym]
    # варианты ошибки: укоротить, удлинить чужим битом, переставить
    others = [c for s, c in codes.items() if s != sym]
    candidates = []
    if len(old) > 1:
        candidates.append(old[:-1])
    candidates.append(old + "0")
    candidates.append(old + "1")
    if others:
        candidates.append(others[0] + "0")
    # убираем те, что совпадают с существующими или являются префиксами
    existing = set(codes.values()) - {old}
    valid_wrong = []
    for w in candidates:
        if w in existing or w == old:
            continue
        # допустим «неверный» даже если ломает Фано — это и есть ошибка
        valid_wrong.append(w)
    if not valid_wrong:
        valid_wrong = [old + "0"]
    wrong = random.choice(valid_wrong)
    codes[sym] = wrong
    return codes, sym, wrong

# ============================================================
# Приложение
# ============================================================
class UnevenCodeApp:
    LEVEL_GAP = 90

    def __init__(self, root):
        self.root = root
        self.root.title("Неравномерный код — бинарное дерево (9 класс)")
        self.root.geometry("1280x860")
        self.root.minsize(1000, 700)

        self.root_node = None
        self.nodes = []
        self.drag = {
            "node": None,
            "ghost": None,       # id овала-призрака
            "ghost_text": None,
            "start_x": 0,
            "start_y": 0,
            "origin_x": 0,
            "origin_y": 0,
        }
        self.task = None
        self.complexity = tk.StringVar(value="Простой")
        self._click_after = None  # для отличия одиночного/двойного клика

        self._build_ui()
        self.new_task()

    # ---------- UI ----------
    def _build_ui(self):
        top = tk.Frame(self.root)
        top.pack(fill=tk.X, padx=8, pady=6)

        tk.Label(top, text="Сложность:", font=("Arial", 10)).pack(side=tk.LEFT)
        for t in ("Простой", "Средний", "Сложный"):
            tk.Radiobutton(top, text=t, variable=self.complexity, value=t,
                           command=self.new_task).pack(side=tk.LEFT, padx=4)

        tk.Button(top, text="Новое задание", command=self.new_task,
                  bg="#1976d2", fg="white").pack(side=tk.LEFT, padx=12)
        tk.Button(top, text="Сбросить дерево", command=self.reset_tree).pack(side=tk.LEFT)
        tk.Button(top, text="Проверить задание", command=self.check_task,
                  bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=12)
        tk.Button(top, text="Выход", command=self.root.destroy).pack(side=tk.RIGHT)

        self.info = tk.Label(self.root, text="", font=("Arial", 11),
                             justify=tk.LEFT, wraplength=1240, anchor="w")
        self.info.pack(fill=tk.X, padx=10, pady=4)

        # --- средняя зона: дерево + таблица ---
        mid = tk.Frame(self.root)
        mid.pack(fill=tk.BOTH, expand=True, padx=8, pady=2)

        canvas_frame = tk.Frame(mid)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg="white",
                                highlightthickness=1, highlightbackground="#888")
        hbar = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        vbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hbar.set, yscrollcommand=vbar.set)
        hbar.pack(side=tk.BOTTOM, fill=tk.X)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas.bind("<Button-1>", self.on_left_down)
        self.canvas.bind("<B1-Motion>", self.on_drag_motion)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_up)
        self.canvas.bind("<Double-Button-1>", self.on_double_click)
        self.canvas.bind("<Button-3>", self.on_right_click)
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            int(-1 * (e.delta / 120)), "units"))
        self.canvas.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))

        table_frame = tk.Frame(mid, width=200)
        table_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(8, 0))
        table_frame.pack_propagate(False)
        tk.Label(table_frame, text="Таблица кодов", font=("Arial", 11, "bold")).pack(pady=4)
        self.treeview = ttk.Treeview(table_frame, columns=("s", "c"), show="headings", height=16)
        self.treeview.heading("s", text="Символ")
        self.treeview.heading("c", text="Код")
        self.treeview.column("s", width=60, anchor="center")
        self.treeview.column("c", width=110, anchor="center")
        self.treeview.pack(fill=tk.BOTH, expand=True)

        # --- нижняя зона: кодирование + канвас расшифровки ---
        bottom = tk.LabelFrame(self.root, text="Кодирование / Декодирование", padx=6, pady=4)
        bottom.pack(fill=tk.BOTH, padx=10, pady=6)

        row = tk.Frame(bottom)
        row.pack(fill=tk.X, pady=2)
        tk.Label(row, text="Текст:").pack(side=tk.LEFT)
        self.encode_entry = tk.Entry(row, font=("Arial", 11))
        self.encode_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        tk.Button(row, text="Закодировать", command=self.do_encode).pack(side=tk.LEFT, padx=4)

        row2 = tk.Frame(bottom)
        row2.pack(fill=tk.X, pady=2)
        tk.Label(row2, text="Биты:").pack(side=tk.LEFT)
        self.decode_entry = tk.Entry(row2, font=("Consolas", 11))
        self.decode_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        tk.Button(row2, text="Раскодировать", command=self.do_decode).pack(side=tk.LEFT, padx=4)

        # канвас визуализации расшифровки
        dec_frame = tk.Frame(bottom)
        dec_frame.pack(fill=tk.BOTH, expand=True, pady=4)
        self.dec_canvas = tk.Canvas(dec_frame, bg="#fafafa", height=120,
                                    highlightthickness=1, highlightbackground="#bbb")
        dec_hbar = tk.Scrollbar(dec_frame, orient=tk.HORIZONTAL, command=self.dec_canvas.xview)
        self.dec_canvas.configure(xscrollcommand=dec_hbar.set)
        dec_hbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.dec_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.status = tk.Label(self.root, text="", font=("Arial", 10), fg="#555", anchor="w")
        self.status.pack(fill=tk.X, padx=10)

    # ---------- дерево: базовые операции ----------
    def clear_tree(self):
        self.canvas.delete("all")
        self.nodes.clear()
        self.root_node = None
        self._clear_ghost()

    def create_root(self):
        self.clear_tree()
        w = max(self.canvas.winfo_width(), 800)
        self.root_node = TreeNode(self.canvas, w // 2, 40, code="")
        self.nodes.append(self.root_node)
        self.update_scrollregion()
        self.refresh_table()

    def layout_positions(self, node, x, y, h_space):
        node.x, node.y = x, y
        if node.left:
            self.layout_positions(node.left, x - h_space, y + self.LEVEL_GAP,
                                  max(h_space / 2, 28))
        if node.right:
            self.layout_positions(node.right, x + h_space, y + self.LEVEL_GAP,
                                  max(h_space / 2, 28))

    def redraw_all(self):
        for n in self.nodes:
            n.draw()
        self.update_scrollregion()

    def update_scrollregion(self):
        self.canvas.update_idletasks()
        bbox = self.canvas.bbox("all")
        if bbox:
            self.canvas.configure(scrollregion=(
                bbox[0] - 50, bbox[1] - 20, bbox[2] + 50, bbox[3] + 40))
        else:
            self.canvas.configure(scrollregion=(0, 0, 800, 600))

    def collect_codes(self):
        return {n.symbol: n.code for n in self.nodes
                if n.is_leaf and n.symbol is not None}

    def refresh_table(self):
        for i in self.treeview.get_children():
            self.treeview.delete(i)
        codes = self.collect_codes()
        for sym in sorted(codes.keys(), key=lambda s: (len(codes[s]), codes[s], s)):
            self.treeview.insert("", tk.END, values=(sym, codes[sym]))

    def find_node_at(self, x, y):
        cx = self.canvas.canvasx(x)
        cy = self.canvas.canvasy(y)
        for n in self.nodes:
            if abs(n.x - cx) <= n.RADIUS and abs(n.y - cy) <= n.RADIUS:
                return n
        return None

    # ---------- взаимодействие ----------
    def on_left_down(self, event):
        # отложенный одиночный клик (чтобы не мешать double-click)
        if self._click_after:
            self.root.after_cancel(self._click_after)
            self._click_after = None

        node = self.find_node_at(event.x, event.y)
        if node is None:
            return

        # подготовка к возможному драгу
        self.drag["node"] = node
        self.drag["origin_x"] = node.x
        self.drag["origin_y"] = node.y
        self.drag["start_x"] = self.canvas.canvasx(event.x)
        self.drag["start_y"] = self.canvas.canvasy(event.y)

        def later():
            self._click_after = None
            self._handle_single_click(node)

        self._click_after = self.root.after(220, later)

    def _handle_single_click(self, node):
        """Одиночный ЛКМ: создать недостающего ребёнка или разветвить лист."""
        if node.is_leaf:
            self.split_leaf(node)
            return
        # есть ровно один ребёнок — создаём недостающего
        if node.left is None:
            self.create_child(node, "0")
        elif node.right is None:
            self.create_child(node, "1")
        # оба есть — ничего (только drag)

    def on_double_click(self, event):
        if self._click_after:
            self.root.after_cancel(self._click_after)
            self._click_after = None
        node = self.find_node_at(event.x, event.y)
        if node and node.is_leaf:
            self.set_symbol(node)

    def on_drag_motion(self, event):
        node = self.drag["node"]
        if node is None:
            return
        # отменяем отложенный клик — это drag
        if self._click_after:
            self.root.after_cancel(self._click_after)
            self._click_after = None

        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        # ограничения для призрака
        gx, gy = self._clamp_pos(node, cx, cy)

        if self.drag["ghost"] is None:
            r = node.RADIUS
            self.drag["ghost"] = self.canvas.create_oval(
                gx - r, gy - r, gx + r, gy + r,
                outline="#ff9800", width=2, dash=(4, 3), tags=("ghost",)
            )
            label = node.symbol or ""
            self.drag["ghost_text"] = self.canvas.create_text(
                gx, gy, text=label, font=("Arial", 11, "bold"),
                fill="#e65100", tags=("ghost",)
            )
        else:
            r = node.RADIUS
            self.canvas.coords(self.drag["ghost"], gx - r, gy - r, gx + r, gy + r)
            self.canvas.coords(self.drag["ghost_text"], gx, gy)

    def on_left_up(self, event):
        node = self.drag["node"]
        if node is None:
            return

        if self.drag["ghost"] is not None:
            # был drag — применяем позицию ко всему поддереву
            cx = self.canvas.canvasx(event.x)
            cy = self.canvas.canvasy(event.y)
            nx, ny = self._clamp_pos(node, cx, cy)
            dx = nx - node.x
            dy = ny - node.y
            self._move_subtree(node, dx, dy)
            self.redraw_all()
            self._clear_ghost()

        self.drag["node"] = None

    def _clamp_pos(self, node, x, y):
        if node.parent:
            min_y = node.parent.y + node.RADIUS * 2 + 12
            y = max(y, min_y)
            mid = node.parent.x
            if node.bit_from_parent == "0":
                x = min(x, mid - 18)
            elif node.bit_from_parent == "1":
                x = max(x, mid + 18)
        else:
            y = max(y, 30)
        return x, y

    def _move_subtree(self, node, dx, dy):
        node.x += dx
        node.y += dy
        if node.left:
            self._move_subtree(node.left, dx, dy)
        if node.right:
            self._move_subtree(node.right, dx, dy)

    def _clear_ghost(self):
        if self.drag["ghost"]:
            self.canvas.delete(self.drag["ghost"])
            self.drag["ghost"] = None
        if self.drag["ghost_text"]:
            self.canvas.delete(self.drag["ghost_text"])
            self.drag["ghost_text"] = None

    def on_right_click(self, event):
        node = self.find_node_at(event.x, event.y)
        if node is None or node is self.root_node:
            return
        if node.is_leaf:
            self._delete_node(node)
        else:
            if messagebox.askyesno("Удаление", "Удалить узел со всем поддеревом?"):
                self._delete_node(node)

    def _delete_node(self, node):
        parent = node.parent
        if parent:
            if parent.left is node:
                parent.left = None
            if parent.right is node:
                parent.right = None

        def collect(n, acc):
            acc.append(n)
            if n.left:
                collect(n.left, acc)
            if n.right:
                collect(n.right, acc)

        to_remove = []
        collect(node, to_remove)
        for n in to_remove:
            n.destroy_visual()
            if n in self.nodes:
                self.nodes.remove(n)
        if parent:
            parent.draw()
        self.refresh_table()
        self.update_scrollregion()
        self.status.config(text="Узел удалён")

    def split_leaf(self, node):
        if not node.is_leaf:
            return
        if node.symbol is not None:
            # символ снимаем молча при разветвлении
            node.symbol = None
        h = 55
        left = TreeNode(self.canvas, node.x - h, node.y + self.LEVEL_GAP,
                        code=node.code + "0", parent=node, bit_from_parent="0")
        right = TreeNode(self.canvas, node.x + h, node.y + self.LEVEL_GAP,
                         code=node.code + "1", parent=node, bit_from_parent="1")
        node.left, node.right = left, right
        self.nodes.extend([left, right])
        node.draw()
        left.draw()
        right.draw()
        self.refresh_table()
        self.update_scrollregion()

    def create_child(self, node, bit):
        """Создать недостающего ребёнка bit ('0' или '1')."""
        h = 55
        if bit == "0" and node.left is None:
            child = TreeNode(self.canvas, node.x - h, node.y + self.LEVEL_GAP,
                             code=node.code + "0", parent=node, bit_from_parent="0")
            node.left = child
            self.nodes.append(child)
            child.draw()
            node.draw()
        elif bit == "1" and node.right is None:
            child = TreeNode(self.canvas, node.x + h, node.y + self.LEVEL_GAP,
                             code=node.code + "1", parent=node, bit_from_parent="1")
            node.right = child
            self.nodes.append(child)
            child.draw()
            node.draw()
        self.refresh_table()
        self.update_scrollregion()

    def set_symbol(self, node):
        if not node.is_leaf:
            return
        sym = simpledialog.askstring("Символ", "Введите один символ:", parent=self.root)
        if not sym:
            return
        sym = sym.strip().upper()
        if len(sym) != 1:
            messagebox.showerror("Ошибка", "Нужен ровно один символ.")
            return
        for n in self.nodes:
            if n is not node and n.symbol == sym:
                messagebox.showerror("Ошибка", f"Символ «{sym}» уже используется.")
                return
        node.symbol = sym
        node.draw()
        self.refresh_table()
        self.status.config(text=f"{sym} → {node.code}")

    def reset_tree(self):
        if messagebox.askyesno("Сброс", "Создать пустое дерево?"):
            self.create_root()

    # ---------- кодирование / визуальная расшифровка ----------
    def do_encode(self):
        text = self.encode_entry.get().upper()
        codes = self.collect_codes()
        if not codes:
            messagebox.showwarning("Внимание", "Нет символов в дереве.")
            return
        bits, missing = [], set()
        for ch in text:
            if ch == " ":
                continue  # пробелы пропускаем при кодировании (или задайте код пробела)
            if ch in codes:
                bits.append(codes[ch])
            else:
                missing.add(ch)
        if missing:
            self.status.config(text=f"Нет кодов для: {', '.join(sorted(missing))}")
            return
        result = "".join(bits)
        self.decode_entry.delete(0, tk.END)
        self.decode_entry.insert(0, result)
        self.status.config(text=f"Закодировано ({len(result)} бит)")

    def do_decode(self):
        bits = self.decode_entry.get().strip().replace(" ", "")
        self._draw_decode_visualization(bits)

    def _draw_decode_visualization(self, bits):
        self.dec_canvas.delete("all")
        codes = self.collect_codes()
        if not codes:
            self.dec_canvas.create_text(10, 20, anchor="w", text="Нет кодов в дереве",
                                        fill="#c62828", font=("Arial", 11))
            return None, None

        inv = {c: s for s, c in codes.items()}
        # сортируем коды по убыванию длины для жадного разбора
        sorted_codes = sorted(inv.keys(), key=len, reverse=True)

        i = 0
        n = len(bits)
        tokens = []  # (symbol_or_None, code_fragment, is_error)

        while i < n:
            found = False
            for c in sorted_codes:
                if bits.startswith(c, i):
                    tokens.append((inv[c], c, False))
                    i += len(c)
                    found = True
                    break
            if not found:
                # ошибка: берём оставшийся фрагмент (до 10 бит)
                frag = bits[i:i + 10]
                tokens.append((None, frag + ("…" if n - i > 10 else ""), True))
                break

        # отрисовка прямоугольниками с переносом строк
        pad_x, pad_y = 8, 10
        box_h = 36
        gap = 6
        line_gap = 14
        x, y = pad_x, pad_y
        max_w = max(self.dec_canvas.winfo_width(), 600) - pad_x

        for sym, code, is_err in tokens:
            label = f"{sym if sym else '?'}\n{code}"
            # измерить
            tmp = self.dec_canvas.create_text(0, 0, text=label, font=("Consolas", 10), anchor="nw")
            bbox = self.dec_canvas.bbox(tmp)
            self.dec_canvas.delete(tmp)
            tw = (bbox[2] - bbox[0]) + 16
            th = box_h

            if x + tw > max_w and x > pad_x:
                x = pad_x
                y += th + line_gap

            fill = "#ffcdd2" if is_err else "#e8f5e9"
            outline = "#c62828" if is_err else "#2e7d32"
            self.dec_canvas.create_rectangle(x, y, x + tw, y + th,
                                             fill=fill, outline=outline, width=2)
            self.dec_canvas.create_text(x + tw / 2, y + th / 2, text=label,
                                        font=("Consolas", 10), justify=tk.CENTER,
                                        fill="#b71c1c" if is_err else "#1b5e20")
            x += tw + gap

        self.dec_canvas.configure(scrollregion=self.dec_canvas.bbox("all") or (0, 0, 100, 80))

        decoded = "".join(t[0] for t in tokens if t[0])
        err = next((t for t in tokens if t[2]), None)
        if err:
            self.status.config(text=f"Расшифровано: «{decoded}» | ошибка на коде «{err[1]}»", fg="#c62828")
        else:
            self.status.config(text=f"Расшифровано: «{decoded}»", fg="#1b5e20")
        return decoded, err

    # ---------- построение дерева по кодам ----------
    def build_tree_from_codes(self, code_map):
        self.create_root()
        for sym, code in code_map.items():
            node = self.root_node
            for bit in code:
                if bit == "0":
                    if node.left is None:
                        ch = TreeNode(self.canvas, 0, 0, code=node.code + "0",
                                      parent=node, bit_from_parent="0")
                        node.left = ch
                        self.nodes.append(ch)
                    node = node.left
                else:
                    if node.right is None:
                        ch = TreeNode(self.canvas, 0, 0, code=node.code + "1",
                                      parent=node, bit_from_parent="1")
                        node.right = ch
                        self.nodes.append(ch)
                    node = node.right
            if node.is_leaf:
                node.symbol = sym
        w = max(self.canvas.winfo_width(), 900)
        self.layout_positions(self.root_node, w // 2, 40, w // 4)
        self.redraw_all()
        self.refresh_table()

    # ---------- задания ----------
    def new_task(self):
        self.encode_entry.delete(0, tk.END)
        self.decode_entry.delete(0, tk.END)
        self.dec_canvas.delete("all")
        self.status.config(text="", fg="#555")
        level = self.complexity.get()
        if level == "Простой":
            self._task_simple()
        elif level == "Средний":
            self._task_medium()
        else:
            self._task_hard()

    def _task_simple(self):
        alphabet = list("АБВГДЕЖ")
        k = random.randint(4, 5)
        symbols = random.sample(alphabet, k)
        codes = generate_prefix_codes(symbols, max_depth=4)
        # короткое сообщение из этих символов
        msg = "".join(random.choices(symbols, k=random.randint(5, 8)))
        encoded = "".join(codes[c] for c in msg)

        self.task = {
            "mode": "build_and_decode",
            "target": codes,
            "encoded": encoded,
            "plaintext": msg,
        }
        self.create_root()
        sample = ", ".join(f"{s}→{codes[s]}" for s in sorted(codes, key=lambda x: (len(codes[x]), codes[x])))
        self.info.config(
            text="ПРОСТОЙ УРОВЕНЬ\n"
                 "Постройте дерево по образцу (ЛКМ — разветвить / добавить ветвь, "
                 "двойной ЛКМ — символ, ПКМ — удалить).\n"
                 f"Образец: {sample}\n"
                 f"Затем раскодируйте: {encoded}"
        )
        self.decode_entry.insert(0, encoded)

    def _task_medium(self):
        alphabet = list("АБВГДЕЖЗИК")
        k = random.randint(5, 6)
        symbols = random.sample(alphabet, k)
        codes = generate_prefix_codes(symbols, max_depth=4)
        missing = random.choice(symbols)
        known = {s: c for s, c in codes.items() if s != missing}
        msg = "".join(random.choices(symbols, k=random.randint(6, 9)))
        # гарантируем, что missing встречается
        if missing not in msg:
            msg = msg[:-1] + missing
        encoded = "".join(codes[c] for c in msg)

        self.task = {
            "mode": "find_missing",
            "target": codes,
            "missing": missing,
            "encoded": encoded,
            "plaintext": msg,
        }
        self.build_tree_from_codes(known)
        known_s = ", ".join(f"{s}→{known[s]}" for s in sorted(known, key=lambda x: (len(known[x]), known[x])))
        self.info.config(
            text="СРЕДНИЙ УРОВЕНЬ\n"
                 f"Неполная таблица (нет кода для «{missing}»). "
                 "По сообщению восстановите недостающий код и достройте дерево.\n"
                 f"Известно: {known_s}\n"
                 f"Сообщение: {encoded}"
        )
        self.decode_entry.insert(0, encoded)

    def _task_hard(self):
        phrase = random.choice(PHRASEOLOGISMS)
        # уникальные буквы (без пробелов)
        letters = sorted(set(ch for ch in phrase if ch != " "))
        codes = generate_prefix_codes(letters, max_depth=5)
        encoded = "".join(codes[ch] for ch in phrase if ch != " ")

        broken, err_sym, wrong = inject_error(codes)
        # дерево строим с ошибкой
        self.build_tree_from_codes(broken)

        self.task = {
            "mode": "fix_error",
            "target": codes,
            "error_sym": err_sym,
            "encoded": encoded,
            "plaintext": phrase.replace(" ", ""),
            "phrase": phrase,
        }
        self.info.config(
            text="СЛОЖНЫЙ УРОВЕНЬ\n"
                 "Дерево построено с ошибкой. Расшифруйте сообщение, найдите и исправьте ошибку.\n"
                 f"Зашифрованный фразеологизм: {encoded}\n"
                 f"(оригинал содержит пробелы; при проверке пробелы игнорируются)"
        )
        self.decode_entry.insert(0, encoded)

    def check_task(self):
        if not self.task:
            return
        codes = self.collect_codes()
        encoded = self.task["encoded"]
        plaintext = self.task["plaintext"]
        decoded, err = self._draw_decode_visualization(encoded)
        ok = (decoded == plaintext and err is None)

        mode = self.task["mode"]
        target = self.task["target"]

        if mode == "build_and_decode":
            if ok and codes == target:
                messagebox.showinfo("Результат", "Верно! Дерево и расшифровка совпадают с заданием.")
                self.status.config(text="Задание выполнено ✓", fg="green")
            elif ok:
                messagebox.showinfo("Результат", "Сообщение верное, но коды отличаются от образца.")
            else:
                messagebox.showwarning("Результат", "Пока неверно. Проверьте дерево.")
        elif mode == "find_missing":
            miss = self.task["missing"]
            if ok and codes.get(miss) == target[miss]:
                messagebox.showinfo("Результат", f"Верно! «{miss}» → {codes[miss]}")
                self.status.config(text="Задание выполнено ✓", fg="green")
            else:
                messagebox.showwarning(
                    "Результат",
                    f"Недостающий код для «{miss}» ещё неверен или сообщение не расшифровывается.\n"
                    f"Ожидается: {target[miss]}"
                )
        elif mode == "fix_error":
            if ok and codes == target:
                messagebox.showinfo(
                    "Результат",
                    f"Ошибка исправлена!\nФразеологизм: {self.task['phrase']}"
                )
                self.status.config(text="Задание выполнено ✓", fg="green")
            elif ok:
                messagebox.showinfo("Результат", "Сообщение читается, но таблица ещё не эталонная.")
            else:
                messagebox.showwarning("Результат", "Ошибка в дереве мешает расшифровке.")

# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = UnevenCodeApp(root)
    root.mainloop()
