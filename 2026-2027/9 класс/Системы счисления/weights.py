import tkinter as tk
from tkinter import messagebox
import random
import math

# ---------------------------------------------------------------------------
# Константы
# ---------------------------------------------------------------------------
GRAVITY = 0.65
MAX_FALL = 16.0
REST_EPS = 0.4

WEIGHT_W, WEIGHT_H = 44, 34
CARGO_W, CARGO_H = 72, 54
PAN_W, PAN_H = 150, 14
SHELF_W = 56
SHELF_STEP = 38          # расстояние между «этажами» этажерки
ROW_BASE = 4          # размер первого ряда
ROW_GROWTH = 1.5      # экспоненциальный рост (каждый следующий ряд ~×1.5)
MAX_ROWS = 5          # страховка
MIN_SCALE = 0.72      # минимальный масштаб гирь при большом количестве


DIGIT_CHARS = "0123456789ABCDEF"

# Нейтральная палитра
BG          = "#2d3436"
PANEL       = "#1e272e"
WEIGHT_COL  = "#5c6b7a"
CARGO_COL   = "#4a5568"
SHELF_COL   = "#636e72"
BEAM_COL    = "#b2bec3"
PAN_COL     = "#636e72"
TEXT_COL    = "#dfe6e9"
ACCENT      = "#8395a7"


class Body:
    def __init__(self, canvas, x, y, w, h, value, color, is_cargo=False, is_sample=False):
        self.canvas = canvas
        self.x = float(x)
        self.y = float(y)
        self.w = float(w)
        self.h = float(h)
        self.value = value
        self.color = color
        self.is_cargo = is_cargo
        self.is_sample = is_sample      # образец на полке (нельзя удалить)
        self.vx = 0.0
        self.vy = 0.0
        self.on_pan = False
        self.resting = True
        self.support = None             # объект, на котором лежит

        self.id = canvas.create_rectangle(
            self.x, self.y, self.x + self.w, self.y + self.h,
            fill=color, outline=TEXT_COL, width=2
        )
        fs = 17 if is_cargo else 14
        self.text_id = canvas.create_text(
            self.x + self.w / 2, self.y + self.h / 2,
            text=str(value), fill=TEXT_COL,
            font=("Segoe UI", fs, "bold")
        )

    @property
    def cx(self): return self.x + self.w * 0.5
    @property
    def cy(self): return self.y + self.h * 0.5
    @property
    def bottom(self): return self.y + self.h
    @property
    def right(self): return self.x + self.w

    def move_to(self, x, y):
        self.x, self.y = float(x), float(y)
        self.redraw()

    def redraw(self):
        self.canvas.coords(self.id, self.x, self.y, self.x + self.w, self.y + self.h)
        self.canvas.coords(self.text_id, self.x + self.w / 2, self.y + self.h / 2)

    def raise_(self):
        self.canvas.tag_raise(self.id)
        self.canvas.tag_raise(self.text_id)

    def contains(self, cx, cy):
        return self.x <= cx <= self.x + self.w and self.y <= cy <= self.y + self.h

    def destroy(self):
        self.canvas.delete(self.id)
        self.canvas.delete(self.text_id)


class BalanceScaleApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Тренажёр: системы счисления на весах")
        self.root.geometry("1120x760")
        self.root.minsize(940, 640)
        self.root.configure(bg=BG)

        self.base = 2
        self.number = 25
        self.max_power = 5
        self.difficulty = "easy"

        self.bodies = []
        self.samples = {}          # value -> sample Body
        self.shelves = []          # list of dicts
        self.right_pan_items = []
        self.left_cargo = None
        self.dragging = None

        # Рычаг
        self.cx = 400
        self.cy = 250
        self.beam_len = 240
        self.tilt = 0.0
        self.tilt_vel = 0.0
        self.max_tilt = 28.0

        self._build_ui()
        self.new_round()
        self.root.after(16, self.loop)

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        top = tk.Frame(self.root, bg=PANEL, height=46)
        top.pack(fill=tk.X)
        top.pack_propagate(False)

        style = dict(font=("Segoe UI", 11, "bold"), bd=0, padx=12, pady=5, cursor="hand2")
        tk.Button(top, text="Новое число", command=self.new_round,
                  bg="#636e72", fg=TEXT_COL, **style).pack(side=tk.LEFT, padx=8, pady=6)
        tk.Button(top, text="Проверить", command=self.check_answer,
                  bg="#b2bec3", fg="#1e272e", **style).pack(side=tk.LEFT, padx=4, pady=6)
        tk.Button(top, text="Настройки", command=self.open_settings,
                  bg="#4a5568", fg=TEXT_COL, **style).pack(side=tk.LEFT, padx=4, pady=6)

        self.info_label = tk.Label(top, text="", bg=PANEL, fg=TEXT_COL, font=("Segoe UI", 12))
        self.info_label.pack(side=tk.LEFT, padx=16)

        self.canvas = tk.Canvas(self.root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<Button-1>", self.on_left_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Button-3>", self.on_right_click)

        bottom = tk.Frame(self.root, bg=PANEL, height=28)
        bottom.pack(fill=tk.X)
        bottom.pack_propagate(False)
        tk.Label(bottom,
                 text="ЛКМ — перетащить  |  ПКМ по гире — удалить  |  ПКМ по полке — удалить все гири этого веса",
                 bg=PANEL, fg=ACCENT, font=("Segoe UI", 9)).pack(pady=4)

    # ------------------------------------------------------------------
    # Новый раунд
    # ------------------------------------------------------------------
    def new_round(self, force_number=None):
        for b in self.bodies:
            b.destroy()
        self.bodies.clear()
        self.samples.clear()
        self.shelves.clear()
        self.right_pan_items.clear()
        self.left_cargo = None
        self.tilt = 0.0
        self.tilt_vel = 0.0
        self.canvas.delete("scale")
        self.canvas.delete("shelf")
        self.canvas.delete("repr")
        self.canvas.delete("string")

        if self.difficulty == "easy":
            self.base = 2
            self.number = force_number if force_number is not None else random.randint(16, 63)
        elif self.difficulty == "medium":
            self.base = random.choice([2, 3, 4])
            self.number = force_number if force_number is not None else random.randint(20, 120)
        elif self.difficulty == "hard":
            self.base = random.choice([8, 9, 11, 12, 13, 14, 15, 16])
            self.number = force_number if force_number is not None else random.randint(30, 255)
        else:
            if force_number is not None:
                self.number = force_number

        self.max_power = 0 if self.number <= 0 else int(math.log(self.number) / math.log(self.base)) + 1

        self.info_label.config(
            text=f"Число: {self.number}₁₀    Основание: {self.base}    [{self._diff_name()}]"
        )
        self._draw_scale()
        self._create_cargo()
        self._create_vertical_shelves()
        self._update_representation()

    def _diff_name(self):
        return {"easy": "Простая", "medium": "Средняя",
                "hard": "Сложная", "custom": "Настраиваемая"}.get(self.difficulty, "")

    # ------------------------------------------------------------------
    # Весы — физический рычаг
    # ------------------------------------------------------------------
    def _draw_scale(self):
        self.canvas.update_idletasks()
        w = max(self.canvas.winfo_width(), 900)
        h = max(self.canvas.winfo_height(), 520)

        self.cx = w // 2 - 100
        self.cy = h // 2 - 60
        self.beam_len = min(250, w // 4)
        self.floor_y = h - 12

        # Стойка
        self.canvas.create_line(self.cx, self.cy - 60, self.cx, self.cy + 100,
                                fill=ACCENT, width=8, tags="scale")
        self.base_y = self.cy + 125
        self.canvas.create_polygon(
            self.cx - 50, self.base_y, self.cx + 50, self.base_y, self.cx, self.cy + 90,
            fill="#4a5568", outline=ACCENT, width=2, tags="scale"
        )
        self.canvas.create_oval(self.cx - 10, self.cy - 10, self.cx + 10, self.cy + 10,
                                fill=BEAM_COL, outline=TEXT_COL, width=2, tags="scale")

        # Коромысло
        self.beam_id = self.canvas.create_line(
            self.cx - self.beam_len, self.cy,
            self.cx + self.beam_len, self.cy,
            fill=BEAM_COL, width=7, tags="scale"
        )

        # Левая чаша + «нити» (треугольник)
        self.left_pan_x = self.cx - self.beam_len
        self.left_pan_y = self.cy + 50
        self.left_string = self.canvas.create_polygon(
            self.left_pan_x, self.cy,
            self.left_pan_x - PAN_W // 2, self.left_pan_y,
            self.left_pan_x + PAN_W // 2, self.left_pan_y,
            fill="", outline=ACCENT, width=2, tags="string"
        )
        self.left_pan_id = self.canvas.create_rectangle(
            self.left_pan_x - PAN_W // 2, self.left_pan_y,
            self.left_pan_x + PAN_W // 2, self.left_pan_y + PAN_H,
            fill=PAN_COL, outline=TEXT_COL, width=2, tags="scale"
        )

        # Правая чаша + «нити»
        self.right_pan_x = self.cx + self.beam_len
        self.right_pan_y = self.cy + 50
        self.right_string = self.canvas.create_polygon(
            self.right_pan_x, self.cy,
            self.right_pan_x - PAN_W // 2, self.right_pan_y,
            self.right_pan_x + PAN_W // 2, self.right_pan_y,
            fill="", outline=ACCENT, width=2, tags="string"
        )
        self.right_pan_id = self.canvas.create_rectangle(
            self.right_pan_x - PAN_W // 2, self.right_pan_y,
            self.right_pan_x + PAN_W // 2, self.right_pan_y + PAN_H,
            fill=PAN_COL, outline=TEXT_COL, width=2, tags="scale"
        )

        # Представление под основанием
        self.repr_id = self.canvas.create_text(
            self.cx, self.base_y + 26,
            text="", fill=TEXT_COL, font=("Consolas", 20, "bold"), tags="repr"
        )

    def _create_cargo(self):
        x = self.left_pan_x - CARGO_W / 2
        y = self.left_pan_y - CARGO_H - 4
        cargo = Body(self.canvas, x, y, CARGO_W, CARGO_H, self.number, CARGO_COL, is_cargo=True)
        cargo.on_pan = True
        cargo.resting = True
        self.bodies.append(cargo)
        self.left_cargo = cargo

    # ------------------------------------------------------------------
    # Вертикальные полки (этажерка)
    # ------------------------------------------------------------------
    def _create_vertical_shelves(self):
        """Одна вертикальная этажерка справа. Каждый этаж — свой вес."""
        self.canvas.update_idletasks()
        start_x = self.right_pan_x + PAN_W // 2 + 70
        start_y = 40

        # Вертикальная стойка этажерки
        total_h = (self.max_power + 1) * SHELF_STEP + 20
        self.canvas.create_line(start_x + SHELF_W // 2, start_y - 10,
                                start_x + SHELF_W // 2, start_y + total_h,
                                fill=ACCENT, width=4, tags="shelf")

        for p in range(self.max_power, -1, -1):
            val = self.base ** p
            idx = self.max_power - p
            sy = start_y + idx * SHELF_STEP

            # Горизонтальная полочка
            self.canvas.create_rectangle(
                start_x, sy, start_x + SHELF_W, sy + 8,
                fill=SHELF_COL, outline=TEXT_COL, width=1, tags="shelf"
            )
            self.canvas.create_text(
                start_x + SHELF_W // 2, sy - 10,
                text=str(val), fill=TEXT_COL, font=("Segoe UI", 11, "bold"), tags="shelf"
            )
            self.shelves.append({
                "x": start_x, "y": sy, "w": SHELF_W, "h": 8,
                "power": p, "value": val,
                "slot_y": sy - WEIGHT_H - 2          # где лежит образец
            })

            # Образец (всегда один)
            self._spawn_sample(val, start_x, sy)

    def _spawn_sample(self, value, shelf_x=None, shelf_y=None):
        """Создаёт/обновляет образец на полке, если ещё можно брать гири этого веса."""
        used = sum(1 for b in self.right_pan_items if b.value == value)
        max_allowed = self.base - 1
        if used >= max_allowed:
            # Убираем образец
            if value in self.samples:
                s = self.samples.pop(value)
                if s in self.bodies:
                    self.bodies.remove(s)
                s.destroy()
            return

        if value in self.samples:
            return  # уже есть

        # Находим полку
        shelf = next((s for s in self.shelves if s["value"] == value), None)
        if not shelf:
            return
        wx = shelf["x"] + (SHELF_W - WEIGHT_W) / 2
        wy = shelf["slot_y"]
        sample = Body(self.canvas, wx, wy, WEIGHT_W, WEIGHT_H, value, WEIGHT_COL, is_sample=True)
        sample.resting = True
        self.bodies.append(sample)
        self.samples[value] = sample

    # ------------------------------------------------------------------
    # Главный цикл
    # ------------------------------------------------------------------
    def loop(self):
        if self.dragging is None:
            self._physics_bodies()
        self._physics_beam()
        self._update_beam_visual()
        self.root.after(16, self.loop)

    def _physics_bodies(self):
        """Падение гирь до пола / чаши / другой гири, затем «прилипание»."""
        for b in self.bodies:
            if b.is_cargo or b.is_sample or b.on_pan:
                continue
            if b.resting:
                continue

            b.vy = min(b.vy + GRAVITY, MAX_FALL)
            b.y += b.vy
            b.x += b.vx
            b.vx *= 0.97

            # 1) Пол
            if b.bottom >= self.floor_y:
                b.y = self.floor_y - b.h
                b.vy = 0
                b.vx = 0
                b.resting = True
                b.support = "floor"
                b.redraw()
                continue

            # 2) Правая чаша
            if self._land_on_pan(b):
                continue

            # 3) Другая гиря
            if self._land_on_body(b):
                continue

            b.redraw()

    def _land_on_pan(self, b):
        """Проверка посадки на правую чашу."""
        pan_top = self.right_pan_y
        pan_l = self.right_pan_x - PAN_W // 2
        pan_r = self.right_pan_x + PAN_W // 2
        if (b.vy >= 0 and
                b.bottom >= pan_top and b.bottom <= pan_top + 20 and
                b.cx >= pan_l and b.cx <= pan_r):
            b.y = pan_top - b.h
            b.vy = 0
            b.vx = 0
            b.resting = True
            b.on_pan = True
            b.support = "pan"
            if b not in self.right_pan_items:
                self.right_pan_items.append(b)
            self._layout_right_pan()
            self._update_representation()
            self._refresh_sample(b.value)
            return True
        return False

    def _land_on_body(self, b):
        """Посадка сверху на другую покоящуюся гирю."""
        for other in self.bodies:
            if other is b or other.is_cargo or other.is_sample:
                continue
            if not other.resting:
                continue
            # Перекрытие по X и касание сверху
            if (b.right > other.x + 4 and b.x < other.right - 4 and
                    b.bottom >= other.y and b.bottom <= other.y + 18 and b.vy >= 0):
                b.y = other.y - b.h
                b.vy = 0
                b.vx = 0
                b.resting = True
                b.support = other
                # Если other на чаше — считаем и эту на чаше
                if other.on_pan or other.support == "pan":
                    b.on_pan = True
                    if b not in self.right_pan_items:
                        self.right_pan_items.append(b)
                    self._layout_right_pan()
                    self._update_representation()
                    self._refresh_sample(b.value)
                b.redraw()
                return True
        return False

    def _physics_beam(self):
        """Рычаг с инерцией и ограничением угла."""
        left = self.number
        right = sum(b.value for b in self.right_pan_items)
        target = max(-self.max_tilt, min(self.max_tilt, (left - right) * 0.4))
        # Простая пружина + демпфирование
        self.tilt_vel += (target - self.tilt) * 0.08
        self.tilt_vel *= 0.85
        self.tilt += self.tilt_vel
        self.tilt = max(-self.max_tilt, min(self.max_tilt, self.tilt))

    def _update_beam_visual(self):
        t = self.tilt
        # Коромысло
        self.canvas.coords(
            self.beam_id,
            self.cx - self.beam_len, self.cy + t,
            self.cx + self.beam_len, self.cy - t
        )
        # Левая чаша
        self.left_pan_y = self.cy + 50 + t
        self.canvas.coords(
            self.left_string,
            self.left_pan_x, self.cy + t * 0.3,
            self.left_pan_x - PAN_W // 2, self.left_pan_y,
            self.left_pan_x + PAN_W // 2, self.left_pan_y
        )
        self.canvas.coords(
            self.left_pan_id,
            self.left_pan_x - PAN_W // 2, self.left_pan_y,
            self.left_pan_x + PAN_W // 2, self.left_pan_y + PAN_H
        )
        # Правая чаша
        self.right_pan_y = self.cy + 50 - t
        self.canvas.coords(
            self.right_string,
            self.right_pan_x, self.cy - t * 0.3,
            self.right_pan_x - PAN_W // 2, self.right_pan_y,
            self.right_pan_x + PAN_W // 2, self.right_pan_y
        )
        self.canvas.coords(
            self.right_pan_id,
            self.right_pan_x - PAN_W // 2, self.right_pan_y,
            self.right_pan_x + PAN_W // 2, self.right_pan_y + PAN_H
        )
        # Груз
        if self.left_cargo:
            self.left_cargo.move_to(self.left_pan_x - CARGO_W / 2,
                                    self.left_pan_y - CARGO_H - 4)
        # Гири на правой
        self._layout_right_pan()

    def _row_capacities(self):
        """Возвращает список ёмкостей рядов: [4, 6, 9, 13, ...]"""
        caps = []
        cap = ROW_BASE
        total = 0
        for _ in range(MAX_ROWS):
            caps.append(int(round(cap)))
            total += caps[-1]
            cap *= ROW_GROWTH
        return caps


    def _layout_right_pan(self):
        """Многорядная раскладка с экспоненциальными барьерами."""
        items = [b for b in self.right_pan_items if b.on_pan]
        if not items:
            return

        n = len(items)
        caps = self._row_capacities()

        # Определяем, сколько рядов реально нужно
        rows = []
        remaining = n
        for cap in caps:
            if remaining <= 0:
                break
            take = min(remaining, cap)
            rows.append(take)
            remaining -= take
        if remaining > 0:          # на всякий случай
            rows.append(remaining)

        num_rows = len(rows)

        # Масштаб: чем больше рядов, тем чуть меньше гири
        scale = 1.0
        if num_rows >= 3:
            scale = max(MIN_SCALE, 1.0 - (num_rows - 2) * 0.09)

        w = WEIGHT_W * scale
        h = WEIGHT_H * scale
        gap_x = 3 * scale
        gap_y = 4 * scale

        # Раскладываем снизу вверх (ряд 0 — самый нижний, на чаше)
        idx = 0
        for row_i, count in enumerate(rows):
            total_w = count * (w + gap_x) - gap_x
            start_x = self.right_pan_x - total_w / 2
            y = self.right_pan_y - (row_i + 1) * (h + gap_y) - 2

            for j in range(count):
                if idx >= n:
                    break
                b = items[idx]
                # Временно меняем размер (если нужно)
                if abs(b.w - w) > 0.5:
                    b.w = w
                    b.h = h
                    # Обновляем и текст
                    self.canvas.itemconfig(b.text_id, font=("Segoe UI", max(10, int(13 * scale)), "bold"))
                b.move_to(start_x + j * (w + gap_x), y)
                b.resting = True
                b.vx = b.vy = 0
                idx += 1

    # ------------------------------------------------------------------
    # Ввод
    # ------------------------------------------------------------------
    def find_body_at(self, cx, cy):
        for b in reversed(self.bodies):
            if not b.is_cargo and b.contains(cx, cy):
                return b
        return None

    def on_left_press(self, event):
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        body = self.find_body_at(cx, cy)
        if not body:
            return

        # Если это образец — создаём настоящую гирю и тащим её
        if body.is_sample:
            real = Body(self.canvas, body.x, body.y, WEIGHT_W, WEIGHT_H, body.value, WEIGHT_COL)
            real.resting = False
            self.bodies.append(real)
            body = real
            # Образец пока оставляем; обновим при отпускании

        self.dragging = (body, cx - body.x, cy - body.y)
        body.raise_()
        body.resting = False
        body.vx = body.vy = 0
        body.support = None
        if body in self.right_pan_items:
            self.right_pan_items.remove(body)
            body.on_pan = False
            self._update_representation()

    def on_drag(self, event):
        if not self.dragging:
            return
        body, ox, oy = self.dragging
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        nx = cx - ox
        ny = cy - oy

        # Простое разрешение наложений при перетаскивании
        body.move_to(nx, ny)
        self._resolve_drag_overlap(body)

    def _resolve_drag_overlap(self, body):
        """Сдвигаем перетаскиваемую гирю, если она пересекается с другими."""
        for other in self.bodies:
            if other is body or other.is_cargo or other.is_sample:
                continue
            ox = min(body.right, other.right) - max(body.x, other.x)
            oy = min(body.bottom, other.bottom) - max(body.y, other.y)
            if ox > 0 and oy > 0:
                if ox < oy:
                    if body.cx < other.cx:
                        body.x -= ox
                    else:
                        body.x += ox
                else:
                    if body.cy < other.cy:
                        body.y -= oy
                    else:
                        body.y += oy
                body.redraw()

    def on_release(self, event):
        if not self.dragging:
            return
        body, _, _ = self.dragging
        self.dragging = None
        body.resting = False
        body.vy = 0.5          # небольшое начальное падение
        body.on_pan = False
        # Обновляем образец (если ещё можно брать)
        self._refresh_sample(body.value)

    def _refresh_sample(self, value):
        """После отпускания / удаления — показать образец, если лимит не исчерпан."""
        if value in self.samples:
            s = self.samples.pop(value)
            if s in self.bodies:
                self.bodies.remove(s)
            s.destroy()
        self._spawn_sample(value)

    def on_right_click(self, event):
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)

        # ПКМ по гире — удалить (кроме образца и груза)
        body = self.find_body_at(cx, cy)
        if body and not body.is_cargo and not body.is_sample:
            val = body.value
            if body in self.right_pan_items:
                self.right_pan_items.remove(body)
            if body in self.bodies:
                self.bodies.remove(body)
            body.destroy()
            self._update_representation()
            self._refresh_sample(val)
            return

        # ПКМ по полке — удалить ВСЕ гири этого веса (не образцы)
        for s in self.shelves:
            if (s["x"] - 10 <= cx <= s["x"] + s["w"] + 10 and
                    s["y"] - 30 <= cy <= s["y"] + 40):
                val = s["value"]
                to_del = [b for b in self.bodies
                          if b.value == val and not b.is_sample and not b.is_cargo]
                for b in to_del:
                    if b in self.right_pan_items:
                        self.right_pan_items.remove(b)
                    self.bodies.remove(b)
                    b.destroy()
                self._update_representation()
                self._refresh_sample(val)
                return

    # ------------------------------------------------------------------
    # Представление
    # ------------------------------------------------------------------
    def _update_representation(self):
        counts = {}
        for b in self.right_pan_items:
            counts[b.value] = counts.get(b.value, 0) + 1

        digits = []
        for p in range(self.max_power, -1, -1):
            digits.append(counts.get(self.base ** p, 0))
        while len(digits) > 1 and digits[0] == 0:
            digits.pop(0)

        if self.base <= 10:
            s = "".join(str(d) for d in digits)
        else:
            s = "".join(DIGIT_CHARS[d] for d in digits)

        self.current_digits = digits
        self.current_total = sum(d * (self.base ** (len(digits) - 1 - i))
                                 for i, d in enumerate(digits))
        self.canvas.itemconfig(self.repr_id, text=f"{s}₍{self.base}₎")

    def check_answer(self):
        if not hasattr(self, "current_total"):
            return
        if self.current_total == self.number:
            messagebox.showinfo("Верно!", f"{self.number}₁₀ = {self._digits_str()}₍{self.base}₎")
        else:
            messagebox.showwarning(
                "Неверно",
                f"Сейчас: {self.current_total}₁₀\nНужно: {self.number}₁₀\n"
                f"Правильно: {self._correct_repr()}₍{self.base}₎"
            )

    def _digits_str(self):
        if self.base <= 10:
            return "".join(str(d) for d in self.current_digits)
        return "".join(DIGIT_CHARS[d] for d in self.current_digits)

    def _correct_repr(self):
        n = self.number
        if n == 0:
            return "0"
        digits = []
        while n:
            digits.append(n % self.base)
            n //= self.base
        digits.reverse()
        if self.base <= 10:
            return "".join(str(d) for d in digits)
        return "".join(DIGIT_CHARS[d] for d in digits)

    # ------------------------------------------------------------------
    # Настройки
    # ------------------------------------------------------------------
    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Настройки")
        win.geometry("400x350")
        win.configure(bg=BG)
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="Сложность", bg=BG, fg=TEXT_COL,
                 font=("Segoe UI", 13, "bold")).pack(pady=(12, 6))

        diff_var = tk.StringVar(value=self.difficulty)
        frame = tk.Frame(win, bg=BG)
        frame.pack()
        for val, txt in [
            ("easy", "Простая (двоичная)"),
            ("medium", "Средняя (осн. 2–4)"),
            ("hard", "Сложная (осн. 8–16 без 10)"),
            ("custom", "Настраиваемая"),
        ]:
            tk.Radiobutton(frame, text=txt, variable=diff_var, value=val,
                           bg=BG, fg=TEXT_COL, selectcolor="#4a5568",
                           activebackground=BG, font=("Segoe UI", 11),
                           command=lambda: toggle()).pack(anchor="w", padx=16, pady=2)

        custom = tk.Frame(win, bg=PANEL, padx=12, pady=8)
        custom.pack(fill=tk.X, padx=16, pady=8)
        tk.Label(custom, text="Основание (2–16):", bg=PANEL, fg=ACCENT).grid(row=0, column=0, sticky="w")
        base_var = tk.IntVar(value=self.base)
        tk.Spinbox(custom, from_=2, to=16, textvariable=base_var, width=5).grid(row=0, column=1, padx=6)
        tk.Label(custom, text="Число (пусто = случайно):", bg=PANEL, fg=ACCENT).grid(row=1, column=0, sticky="w")
        num_var = tk.StringVar()
        tk.Entry(custom, textvariable=num_var, width=8).grid(row=1, column=1, padx=6, pady=4)

        def toggle():
            st = "normal" if diff_var.get() == "custom" else "disabled"
            for ch in custom.winfo_children():
                try: ch.configure(state=st)
                except tk.TclError: pass

        def apply():
            self.difficulty = diff_var.get()
            if self.difficulty == "custom":
                b = base_var.get()
                if not 2 <= b <= 16:
                    messagebox.showerror("Ошибка", "Основание 2–16", parent=win)
                    return
                self.base = b
                txt = num_var.get().strip()
                force = int(txt) if txt.isdigit() else None
                win.destroy()
                self.new_round(force_number=force)
            else:
                win.destroy()
                self.new_round()

        tk.Button(win, text="Применить", command=apply,
                  bg="#636e72", fg=TEXT_COL, font=("Segoe UI", 11, "bold"),
                  bd=0, padx=14, pady=6, cursor="hand2").pack(pady=10)
        toggle()


if __name__ == "__main__":
    root = tk.Tk()
    app = BalanceScaleApp(root)
    root.mainloop()
