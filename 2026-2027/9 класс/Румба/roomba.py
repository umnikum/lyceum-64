#!/usr/bin/env python3.12
"""
roomba.py – Roomba Dust-Cleaning Genetic Algorithm
20 robots in a 5×4 grid of rooms, simultaneous simulation
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import math
import random
import csv
import os
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
import time

# ============================================================
# Configuration
# ============================================================
ROOM_SIZE = 5.0
ROBOT_RADIUS = 0.17
SENSOR_RANGE = 1.15
SENSOR_ANGLE = 90.0
DT = 0.13
EVAL_STEPS = 420
MAX_DUST = 10
DUST_SPAWN_EVERY = 40
POP_SIZE = 20
ELITE_COUNT = 2
TOURNAMENT_SIZE = 3
MUTATION_RATE = 0.20
GENERATIONS = 100

# Visual grid
COLS, ROWS = 5, 4
MINI_SCALE = 38          # pixels per meter for the 5×4 grid
GAP = 8
MINI_ROOM_PX = int(ROOM_SIZE * MINI_SCALE)
CANVAS_W = COLS * (MINI_ROOM_PX + GAP) + GAP + 20
CANVAS_H = ROWS * (MINI_ROOM_PX + GAP) + GAP + 20

GENE_NAMES = [
    "patrol_speed", "pursue_speed", "dust_thresh", "dust_turn_gain",
    "obs_thresh", "obs_turn_gain", "reverse_thresh", "patrol_turn_bias",
    "turn_speed", "jitter", "wall_prefer", "backup_speed"
]

GENE_RANGES = {
    "patrol_speed":    (0.55, 3.4, 0.20),
    "pursue_speed":    (0.9, 4.2, 0.25),
    "dust_thresh":     (0.45, 1.55, 0.12),
    "dust_turn_gain":  (0.4, 2.9, 0.22),
    "obs_thresh":      (0.28, 1.15, 0.10),
    "obs_turn_gain":   (0.7, 3.6, 0.28),
    "reverse_thresh":  (0.18, 0.55, 0.06),
    "patrol_turn_bias":(-1.5, 1.5, 0.20),
    "turn_speed":      (10.0, 30.0, 2.0),
    "jitter":          (0.0, 0.65, 0.08),
    "wall_prefer":     (-1.0, 1.0, 0.15),
    "backup_speed":    (0.4, 2.3, 0.15),
}

CSV_FILE = "roomba_log.csv"

# ============================================================
# Helpers
# ============================================================
def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def angle_diff(a, b):
    return (a - b + 180) % 360 - 180

def circle_rect_collision(cx, cy, r, rx, ry, rw, rh):
    closest_x = clamp(cx, rx, rx + rw)
    closest_y = clamp(cy, ry, ry + rh)
    dx = cx - closest_x
    dy = cy - closest_y
    return dx*dx + dy*dy < r*r

# ============================================================
# Data
# ============================================================
@dataclass
class Rect:
    x: float
    y: float
    w: float
    h: float

@dataclass
class Dust:
    x: float
    y: float
    alive: bool = True

@dataclass
class Sensors:
    obs_dist: Optional[float] = None
    obs_angle: Optional[float] = None
    dust_dist: Optional[float] = None
    dust_angle: Optional[float] = None

# ============================================================
# Genome operators
# ============================================================
def random_genome() -> Dict[str, float]:
    return {name: random.uniform(*GENE_RANGES[name][:2]) for name in GENE_NAMES}

def mutate(g: Dict[str, float]) -> Dict[str, float]:
    new_g = g.copy()
    for name in GENE_NAMES:
        if random.random() < MUTATION_RATE:
            lo, hi, sigma = GENE_RANGES[name]
            new_g[name] = clamp(new_g[name] + random.gauss(0, sigma), lo, hi)
    return new_g

def crossover(g1: Dict[str, float], g2: Dict[str, float]) -> Dict[str, float]:
    child = {}
    for name in GENE_NAMES:
        if random.random() < 0.5:
            child[name] = g1[name]
        else:
            child[name] = g2[name]
        if random.random() < 0.3:
            child[name] = 0.55 * g1[name] + 0.45 * g2[name]
            lo, hi, _ = GENE_RANGES[name]
            child[name] = clamp(child[name], lo, hi)
    return child

def genome_to_list(g: Dict[str, float]) -> List[float]:
    return [g[n] for n in GENE_NAMES]

def list_to_genome(vals: List[float]) -> Dict[str, float]:
    if len(vals) != len(GENE_NAMES):
        raise ValueError(f"Need exactly {len(GENE_NAMES)} values")
    g = {}
    for i, name in enumerate(GENE_NAMES):
        lo, hi, _ = GENE_RANGES[name]
        g[name] = clamp(float(vals[i]), lo, hi)
    return g

# ============================================================
# Environment & Roomba
# ============================================================
FURNITURE_TEMPLATE = [
    Rect(1.0, 1.0, 0.9, 0.6),
    Rect(3.2, 0.8, 0.7, 1.1),
    Rect(0.6, 3.0, 1.2, 0.7),
    Rect(2.5, 3.3, 0.8, 0.9),
    Rect(3.8, 2.4, 0.7, 0.7),
]

def make_shared_dust_positions(n=6) -> List[Tuple[float, float]]:
    """Generate one set of dust positions used by all rooms"""
    positions = []
    for _ in range(n):
        for _attempt in range(40):
            x = random.uniform(0.35, ROOM_SIZE - 0.35)
            y = random.uniform(0.35, ROOM_SIZE - 0.35)
            bad = any(circle_rect_collision(x, y, 0.15, f.x, f.y, f.w, f.h)
                      for f in FURNITURE_TEMPLATE)
            if not bad:
                positions.append((x, y))
                break
    return positions

class Environment:
    def __init__(self, shared_dust_pos: List[Tuple[float, float]]):
        self.furniture = [Rect(f.x, f.y, f.w, f.h) for f in FURNITURE_TEMPLATE]
        self.dusts = [Dust(x, y) for x, y in shared_dust_pos]
        self.step = 0

    def reset(self, shared_dust_pos: List[Tuple[float, float]]):
        self.dusts = [Dust(x, y) for x, y in shared_dust_pos]
        self.step = 0

    def spawn_extra_dust(self, shared_extra: List[Tuple[float, float]]):
        for x, y in shared_extra:
            if len([d for d in self.dusts if d.alive]) < MAX_DUST:
                self.dusts.append(Dust(x, y))

    def is_collision(self, x, y, radius=ROBOT_RADIUS) -> bool:
        if (x - radius < 0 or x + radius > ROOM_SIZE or
            y - radius < 0 or y + radius > ROOM_SIZE):
            return True
        for f in self.furniture:
            if circle_rect_collision(x, y, radius, f.x, f.y, f.w, f.h):
                return True
        return False

    def get_sensors(self, x, y, angle) -> Sensors:
        s = Sensors()
        half = SENSOR_ANGLE / 2.0

        # Obstacles (furniture corners + wall approximations)
        cand_obs = []
        # walls
        for wx, wy in [(0.0, y), (ROOM_SIZE, y), (x, 0.0), (x, ROOM_SIZE)]:
            dx, dy = wx - x, wy - y
            dist = math.hypot(dx, dy)
            if 0.01 < dist <= SENSOR_RANGE:
                rel = angle_diff(math.degrees(math.atan2(dy, dx)), angle)
                if abs(rel) <= half:
                    cand_obs.append((dist, rel))
        # furniture
        for f in self.furniture:
            pts = [(f.x, f.y), (f.x+f.w, f.y), (f.x, f.y+f.h), (f.x+f.w, f.y+f.h),
                   (f.x+f.w/2, f.y), (f.x+f.w/2, f.y+f.h),
                   (f.x, f.y+f.h/2), (f.x+f.w, f.y+f.h/2)]
            for px, py in pts:
                dx, dy = px - x, py - y
                dist = math.hypot(dx, dy)
                if 0.01 < dist <= SENSOR_RANGE:
                    rel = angle_diff(math.degrees(math.atan2(dy, dx)), angle)
                    if abs(rel) <= half:
                        cand_obs.append((dist, rel))
        if cand_obs:
            cand_obs.sort()
            s.obs_dist, s.obs_angle = cand_obs[0]

        # Dust
        cand_dust = []
        for d in self.dusts:
            if not d.alive:
                continue
            dx, dy = d.x - x, d.y - y
            dist = math.hypot(dx, dy)
            if dist <= SENSOR_RANGE:
                rel = angle_diff(math.degrees(math.atan2(dy, dx)), angle)
                if abs(rel) <= half:
                    cand_dust.append((dist, rel))
        if cand_dust:
            cand_dust.sort()
            s.dust_dist, s.dust_angle = cand_dust[0]
        return s

class Roomba:
    def __init__(self, genome: Dict[str, float], env: Environment):
        self.genome = genome
        self.env = env
        self.x = 0.55
        self.y = 0.55
        self.angle = random.uniform(0, 360)
        self.cleaned = 0

    def reset(self, angle=None):
        self.x = 0.55
        self.y = 0.55
        self.angle = angle if angle is not None else random.uniform(0, 360)
        self.cleaned = 0

    def decide(self, sensors: Sensors) -> Tuple[float, float]:
        g = self.genome
        speed = g["patrol_speed"]
        turn = g["patrol_turn_bias"] * 0.5 + random.uniform(-g["jitter"], g["jitter"])

        if sensors.dust_dist is not None and sensors.dust_dist < g["dust_thresh"]:
            speed = g["pursue_speed"]
            turn = (sensors.dust_angle / 45.0) * g["dust_turn_gain"] * 6.0
            return speed, turn

        if sensors.obs_dist is not None and sensors.obs_dist < g["obs_thresh"]:
            if sensors.obs_dist < g["reverse_thresh"]:
                speed = -g["backup_speed"]
                turn = random.choice([-1.0, 1.0]) * g["turn_speed"] * 0.7
            else:
                away = -1.0 if (sensors.obs_angle or 0) > 0 else 1.0
                turn = away * g["obs_turn_gain"] * 5.0
                speed = max(0.3, g["patrol_speed"] * 0.45)
            return speed, turn

        turn += g["wall_prefer"] * 0.4
        return speed, turn

    def step(self):
        sensors = self.env.get_sensors(self.x, self.y, self.angle)
        speed, turn = self.decide(sensors)

        # Turn always allowed
        max_turn = self.genome["turn_speed"]
        self.angle = (self.angle + clamp(turn, -max_turn, max_turn)) % 360

        # Move
        rad = math.radians(self.angle)
        dx = math.cos(rad) * speed * DT
        dy = math.sin(rad) * speed * DT
        new_x = self.x + dx
        new_y = self.y + dy

        if not self.env.is_collision(new_x, new_y):
            self.x = new_x
            self.y = new_y

        # Clean
        for d in self.env.dusts:
            if d.alive and math.hypot(d.x - self.x, d.y - self.y) < ROBOT_RADIUS + 0.09:
                d.alive = False
                self.cleaned += 1

# ============================================================
# Application
# ============================================================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roomba GA – 20 simultaneous rooms")
        self.geometry("1280x900")

        self.population = [random_genome() for _ in range(POP_SIZE)]
        self.fitnesses = [0] * POP_SIZE
        self.generation = 0
        self.running = False
        self.fast_mode = tk.BooleanVar(value=False)   # default False so you can watch
        self.best_genome = None
        self.best_fitness = -1

        # Shared dust for the whole generation
        self.shared_dust = make_shared_dust_positions(7)
        self.extra_dust_schedule = []   # list of (step, [(x,y), ...])

        self.envs: List[Environment] = []
        self.robots: List[Roomba] = []
        self._rebuild_worlds()

        self._build_ui()
        self._init_csv()
        self.draw_all()

    def _rebuild_worlds(self):
        self.envs = [Environment(self.shared_dust) for _ in range(POP_SIZE)]
        self.robots = [Roomba(self.population[i], self.envs[i]) for i in range(POP_SIZE)]

    def _build_ui(self):
        main = ttk.Frame(self)
        main.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        left = ttk.Frame(main)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(left, width=CANVAS_W, height=CANVAS_H, bg="#0d1b2a")
        self.canvas.pack(padx=4, pady=4)

        right = ttk.Frame(main, width=340)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=6)
        right.pack_propagate(False)

        ttk.Label(right, text="Evolution", font=("Segoe UI", 12, "bold")).pack(pady=(0, 4))
        self.btn_start = ttk.Button(right, text="Start Evolution", command=self.start_evolution)
        self.btn_start.pack(fill=tk.X, pady=2)
        self.btn_stop = ttk.Button(right, text="Stop", command=self.stop_evolution, state=tk.DISABLED)
        self.btn_stop.pack(fill=tk.X, pady=2)

        ttk.Checkbutton(right, text="Fast mode (skip frames)", variable=self.fast_mode).pack(anchor=tk.W, pady=4)

        self.lbl_status = ttk.Label(right, text="Generation 0 – Ready", font=("Consolas", 10))
        self.lbl_status.pack(pady=6, anchor=tk.W)
        self.lbl_best = ttk.Label(right, text="Best: –", font=("Consolas", 10))
        self.lbl_best.pack(anchor=tk.W)

        ttk.Separator(right).pack(fill=tk.X, pady=8)
        ttk.Label(right, text="Fitness (5×4)", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W)
        self.pop_frame = ttk.Frame(right)
        self.pop_frame.pack(fill=tk.X)
        self.pop_labels = []
        for i in range(POP_SIZE):
            lb = ttk.Label(self.pop_frame, text=f"{i:2d}: –", width=12, font=("Consolas", 8))
            lb.grid(row=i // 5, column=i % 5, sticky="w", padx=1, pady=1)
            self.pop_labels.append(lb)

        ttk.Separator(right).pack(fill=tk.X, pady=10)
        ttk.Label(right, text="Demo specific genome", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W)
        self.demo_text = scrolledtext.ScrolledText(right, height=5, width=38, font=("Consolas", 9))
        self.demo_text.pack(fill=tk.X, pady=2)
        ttk.Button(right, text="Run Demo (slot 0)", command=self.run_demo).pack(fill=tk.X, pady=2)
        ttk.Button(right, text="Load Best → Demo", command=self.load_best).pack(fill=tk.X, pady=2)

        ttk.Label(right, text="Gene order:\n" + ", ".join(GENE_NAMES),
                  font=("Consolas", 7), wraplength=320).pack(anchor=tk.W, pady=6)

    def _init_csv(self):
        if not os.path.exists(CSV_FILE):
            with open(CSV_FILE, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["generation", "individual", "parent1", "parent2", "fitness"] + GENE_NAMES)

    def log_individual(self, gen, idx, fitness, genome, p1=-1, p2=-1):
        with open(CSV_FILE, "a", newline="") as f:
            w = csv.writer(f)
            w.writerow([gen, idx, p1, p2, fitness] + genome_to_list(genome))

    def cell_origin(self, idx: int) -> Tuple[int, int]:
        col = idx % COLS
        row = idx // COLS
        ox = GAP + col * (MINI_ROOM_PX + GAP)
        oy = GAP + row * (MINI_ROOM_PX + GAP)
        return ox, oy

    def draw_all(self):
        self.canvas.delete("all")
        for i in range(POP_SIZE):
            ox, oy = self.cell_origin(i)
            # room background
            self.canvas.create_rectangle(ox, oy, ox + MINI_ROOM_PX, oy + MINI_ROOM_PX,
                                         fill="#1b263b", outline="#415a77", width=1)
            # furniture
            for f in self.envs[i].furniture:
                self.canvas.create_rectangle(
                    ox + f.x * MINI_SCALE, oy + f.y * MINI_SCALE,
                    ox + (f.x + f.w) * MINI_SCALE, oy + (f.y + f.h) * MINI_SCALE,
                    fill="#e63946", outline="#a4161a")
            # dust
            for d in self.envs[i].dusts:
                if d.alive:
                    r = 3
                    self.canvas.create_oval(
                        ox + d.x*MINI_SCALE - r, oy + d.y*MINI_SCALE - r,
                        ox + d.x*MINI_SCALE + r, oy + d.y*MINI_SCALE + r,
                        fill="#ffd60a", outline="")
            # robot
            rbt = self.robots[i]
            rx = ox + rbt.x * MINI_SCALE
            ry = oy + rbt.y * MINI_SCALE
            rad = ROBOT_RADIUS * MINI_SCALE
            self.canvas.create_oval(rx-rad, ry-rad, rx+rad, ry+rad,
                                    fill="#2a9d8f", outline="#1d3557", width=1)
            ang = math.radians(rbt.angle)
            self.canvas.create_line(rx, ry,
                                    rx + math.cos(ang)*rad*1.5,
                                    ry + math.sin(ang)*rad*1.5,
                                    fill="white", width=2)
            # index + cleaned
            self.canvas.create_text(ox + 4, oy + 4, anchor="nw",
                                    text=f"{i}:{rbt.cleaned}", fill="#a8dadc",
                                    font=("Consolas", 8))

    def evaluate_generation(self, animate=True):
        """Run all 20 robots in parallel for EVAL_STEPS"""
        # New shared dust for this generation
        self.shared_dust = make_shared_dust_positions(7)
        for env in self.envs:
            env.reset(self.shared_dust)

        for i, r in enumerate(self.robots):
            r.genome = self.population[i]
            r.reset()

        # Pre-generate a few extra dust waves (same for everyone)
        extra_waves = []
        for step in range(DUST_SPAWN_EVERY, EVAL_STEPS, DUST_SPAWN_EVERY):
            extra_waves.append((step, make_shared_dust_positions(2)))

        for step in range(EVAL_STEPS):
            # spawn extra dust at the same moments
            for wave_step, positions in extra_waves:
                if step == wave_step:
                    for env in self.envs:
                        env.spawn_extra_dust(positions)

            for r in self.robots:
                r.step()

            if animate:
                if self.fast_mode.get():
                    if step % 12 == 0:
                        self.draw_all()
                        self.update()
                else:
                    self.draw_all()
                    self.update()
                    time.sleep(0.006)

        # collect fitness
        for i, r in enumerate(self.robots):
            self.fitnesses[i] = r.cleaned
            self.pop_labels[i].config(text=f"{i:2d}: {r.cleaned}")
            self.log_individual(self.generation, i, r.cleaned, self.population[i])
            if r.cleaned > self.best_fitness:
                self.best_fitness = r.cleaned
                self.best_genome = self.population[i].copy()
                self.lbl_best.config(text=f"Best: {self.best_fitness}")

    def start_evolution(self):
        if self.running:
            return
        self.running = True
        self.btn_start.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        self.after(40, self.evolution_loop)

    def stop_evolution(self):
        self.running = False
        self.btn_start.config(state=tk.NORMAL)
        self.btn_stop.config(state=tk.DISABLED)

    def evolution_loop(self):
        if not self.running or self.generation >= GENERATIONS:
            self.stop_evolution()
            self.lbl_status.config(text=f"Finished – Generation {self.generation}")
            return

        self.lbl_status.config(text=f"Generation {self.generation} – evaluating…")
        self.evaluate_generation(animate=True)

        # next population
        new_pop = []
        ranked = sorted(range(POP_SIZE), key=lambda k: self.fitnesses[k], reverse=True)
        for e in range(ELITE_COUNT):
            new_pop.append(self.population[ranked[e]].copy())

        while len(new_pop) < POP_SIZE:
            def tourney():
                cands = random.sample(range(POP_SIZE), TOURNAMENT_SIZE)
                return max(cands, key=lambda c: self.fitnesses[c])
            p1, p2 = tourney(), tourney()
            child = mutate(crossover(self.population[p1], self.population[p2]))
            new_pop.append(child)

        self.population = new_pop
        self.generation += 1
        self.lbl_status.config(text=f"Generation {self.generation} | Best {self.best_fitness}")
        self.after(20, self.evolution_loop)

    def run_demo(self):
        self.stop_evolution()
        raw = self.demo_text.get("1.0", tk.END).strip()
        if not raw:
            messagebox.showinfo("Demo", "Paste 12 numbers first.")
            return
        try:
            vals = [float(x) for x in raw.replace(",", " ").split()]
            genome = list_to_genome(vals)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        # Put the demo genome into slot 0 and run a full evaluation with animation
        self.population[0] = genome
        self.shared_dust = make_shared_dust_positions(8)
        self.envs[0].reset(self.shared_dust)
        self.robots[0].genome = genome
        self.robots[0].reset()
        self.lbl_status.config(text="Demo running in room 0…")
        self.evaluate_generation(animate=True)   # will overwrite other fitnesses, but ok for demo
        self.lbl_status.config(text=f"Demo finished – room 0 cleaned {self.robots[0].cleaned}")

    def load_best(self):
        if self.best_genome is None:
            messagebox.showinfo("Info", "Run evolution first.")
            return
        self.demo_text.delete("1.0", tk.END)
        self.demo_text.insert(tk.END, ", ".join(f"{v:.4f}" for v in genome_to_list(self.best_genome)))

if __name__ == "__main__":
    app = App()
    app.mainloop()
