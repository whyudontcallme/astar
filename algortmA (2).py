"""
Визуализатор алгоритмов поиска пути
Версия 3.1
"""

import pygame
import math
import json
import random
import time
from datetime import datetime
from queue import PriorityQueue, Queue
from pathlib import Path

# =============================================================================
# НАСТРОЙКИ
# =============================================================================

VERSION = "3.1"
FPS = 60

WIDTH = 1100
HEIGHT = 700
GRID_SIZE = 25
CELL_SIZE = 24
GRID_OFFSET_X = 50
GRID_OFFSET_Y = 80

# Цветовая палитра
COLORS = {
    "bg_primary": (15, 15, 25),
    "bg_secondary": (25, 25, 40),
    "bg_card": (35, 35, 55),
    "bg_hover": (45, 45, 70),
    
    "text_primary": (255, 255, 255),
    "text_secondary": (180, 180, 200),
    "text_muted": (100, 100, 120),
    
    "accent_primary": (99, 102, 241),
    "accent_secondary": (168, 85, 247),
    
    "success": (34, 197, 94),
    "warning": (234, 179, 8),
    "danger": (239, 68, 68),
    "info": (59, 130, 246),
    
    "node_start": (34, 197, 94),
    "node_end": (239, 68, 68),
    "node_wall": (71, 85, 105),
    "node_visited": (59, 130, 246),
    "node_open": (147, 51, 234),
    "node_path": (236, 72, 153),
    "node_empty": (30, 41, 59),
    "grid_line": (51, 65, 85),
}

# Инициализация
pygame.init()
WIN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(f"Визуализатор поиска пути v{VERSION}")
clock = pygame.time.Clock()

# Шрифты
title_font = pygame.font.Font(None, 44)
heading_font = pygame.font.Font(None, 28)
button_font = pygame.font.Font(None, 22)
body_font = pygame.font.Font(None, 18)
small_font = pygame.font.Font(None, 16)
icon_font = pygame.font.Font(None, 24)

# =============================================================================
# КЛАССЫ
# =============================================================================

class Node:
    def __init__(self, row, col, size):
        self.row = row
        self.col = col
        self.x = GRID_OFFSET_X + col * size
        self.y = GRID_OFFSET_Y + row * size
        self.size = size
        self.state = "empty"
        self.distance = float('inf')
        self.previous = None
        self.g_score = float('inf')
        self.f_score = float('inf')
        self.pulse = 0
    
    def get_pos(self):
        return (self.row, self.col)
    
    def reset(self):
        self.state = "empty"
        self.distance = float('inf')
        self.previous = None
        self.g_score = float('inf')
        self.f_score = float('inf')
        self.pulse = 0
    
    def reset_path(self):
        self.distance = float('inf')
        self.previous = None
        self.g_score = float('inf')
        self.f_score = float('inf')
        if self.state not in ["start", "end", "wall"]:
            self.state = "empty"
    
    def set_state(self, state):
        self.state = state
        self.pulse = 10
    
    def update_neighbors(self, grid, rows):
        self.neighbors = []
        for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            nr, nc = self.row + dr, self.col + dc
            if 0 <= nr < rows and 0 <= nc < rows:
                if grid[nr][nc].state != "wall":
                    self.neighbors.append(grid[nr][nc])
    
    def get_color(self):
        colors = {
            "empty": COLORS["node_empty"],
            "start": COLORS["node_start"],
            "end": COLORS["node_end"],
            "wall": COLORS["node_wall"],
            "visited": COLORS["node_visited"],
            "open": COLORS["node_open"],
            "path": COLORS["node_path"],
        }
        base = colors.get(self.state, COLORS["node_empty"])
        if self.pulse > 0:
            factor = 1 + math.sin(self.pulse * 0.5) * 0.3
            return (min(255, int(base[0] * factor)),
                    min(255, int(base[1] * factor)),
                    min(255, int(base[2] * factor)))
        return base
    
    def draw(self, win):
        if self.pulse > 0:
            self.pulse -= 0.5
        
        color = self.get_color()
        padding = 2
        rect = pygame.Rect(self.x + padding, self.y + padding,
                          self.size - padding * 2, self.size - padding * 2)
        
        if self.state in ["start", "end", "path"]:
            glow_surf = pygame.Surface((self.size + 4, self.size + 4), pygame.SRCALPHA)
            glow_color = (*color, 80)
            pygame.draw.rect(glow_surf, glow_color, (0, 0, self.size + 4, self.size + 4), border_radius=6)
            win.blit(glow_surf, (self.x - 2, self.y - 2))
        
        pygame.draw.rect(win, color, rect, border_radius=4)
        
        highlight = pygame.Rect(self.x + padding + 2, self.y + padding + 2,
                               self.size - padding * 2 - 4, 4)
        pygame.draw.rect(win, (min(255, color[0] + 40), min(255, color[1] + 40), 
                               min(255, color[2] + 40)), highlight, border_radius=2)
        
        if self.state == "start":
            text = icon_font.render("A", True, (255, 255, 255))
            text_rect = text.get_rect(center=(self.x + self.size // 2, self.y + self.size // 2))
            win.blit(text, text_rect)
        elif self.state == "end":
            text = icon_font.render("B", True, (255, 255, 255))
            text_rect = text.get_rect(center=(self.x + self.size // 2, self.y + self.size // 2))
            win.blit(text, text_rect)
    
    def __lt__(self, other):
        return self.distance < other.distance if hasattr(other, 'distance') else False


class Button:
    def __init__(self, x, y, width, height, text, style="normal"):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.style = style
        self.hover = False
        self.active = False
        self.disabled = False
        self.scale = 1.0
    
    def draw(self, win):
        if self.scale < 1.0:
            self.scale += 0.1
        
        if self.disabled:
            base = (60, 60, 80)
            text_color = (100, 100, 120)
        elif self.active:
            base = COLORS["accent_secondary"]
            text_color = COLORS["text_primary"]
        elif self.hover:
            base = COLORS["bg_hover"]
            text_color = COLORS["text_primary"]
        else:
            base = COLORS["bg_card"]
            text_color = COLORS["text_primary"]
        
        if self.style == "success":
            base = COLORS["success"]
            text_color = COLORS["text_primary"]
        elif self.style == "danger":
            base = COLORS["danger"]
            text_color = COLORS["text_primary"]
        elif self.style == "warning":
            base = COLORS["warning"]
            text_color = (30, 30, 40)
        
        shadow_rect = self.rect.copy()
        shadow_rect.y += 3
        pygame.draw.rect(win, (0, 0, 0, 60), shadow_rect, border_radius=8)
        pygame.draw.rect(win, base, self.rect, border_radius=8)
        
        text_surf = button_font.render(self.text, True, text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        win.blit(text_surf, text_rect)
        
        if self.hover and not self.disabled:
            pygame.draw.rect(win, COLORS["accent_primary"], self.rect, 2, border_radius=8)
    
    def check_hover(self, pos):
        self.hover = self.rect.collidepoint(pos) and not self.disabled
    
    def clicked(self, pos, event):
        if self.disabled:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(pos):
                self.scale = 0.95
                return True
        if self.scale < 1.0:
            self.scale = min(1.0, self.scale + 0.1)
        return False


class Slider:
    def __init__(self, x, y, width, min_val, max_val, initial, label=""):
        self.rect = pygame.Rect(x, y, width, 8)
        self.min = min_val
        self.max = max_val
        self.value = initial
        self.label = label
        self.dragging = False
        self.handle_x = x + (initial - min_val) / (max_val - min_val) * width
    
    def draw(self, win):
        shadow_rect = self.rect.copy()
        shadow_rect.y += 2
        pygame.draw.rect(win, (0, 0, 0, 40), shadow_rect, border_radius=4)
        pygame.draw.rect(win, COLORS["bg_card"], self.rect, border_radius=4)
        
        fill_width = (self.value - self.min) / (self.max - self.min) * self.rect.width
        for i in range(int(fill_width)):
            ratio = i / max(1, fill_width)
            r = int(COLORS["accent_primary"][0] + (COLORS["accent_secondary"][0] - COLORS["accent_primary"][0]) * ratio)
            g = int(COLORS["accent_primary"][1] + (COLORS["accent_secondary"][1] - COLORS["accent_primary"][1]) * ratio)
            b = int(COLORS["accent_primary"][2] + (COLORS["accent_secondary"][2] - COLORS["accent_primary"][2]) * ratio)
            pygame.draw.line(win, (r, g, b), (self.rect.x + i, self.rect.y),
                           (self.rect.x + i, self.rect.y + self.rect.height))
        
        handle_color = COLORS["accent_secondary"] if self.dragging else COLORS["accent_primary"]
        pygame.draw.circle(win, handle_color, (int(self.handle_x), self.rect.centery), 10)
        pygame.draw.circle(win, COLORS["text_primary"], (int(self.handle_x), self.rect.centery), 10, 2)
        
        value_text = body_font.render(str(int(self.value)), True, COLORS["text_primary"])
        win.blit(value_text, (self.rect.right + 10, self.rect.y - 3))
        
        if self.label:
            label_text = small_font.render(self.label, True, COLORS["text_secondary"])
            win.blit(label_text, (self.rect.x, self.rect.y - 18))
    
    def update(self, pos, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(pos):
                self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self.handle_x = max(self.rect.left, min(pos[0], self.rect.right))
            ratio = (self.handle_x - self.rect.left) / self.rect.width
            self.value = self.min + ratio * (self.max - self.min)


class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.vx = random.uniform(-4, 4)
        self.vy = random.uniform(-4, 4)
        self.life = 50
        self.size = random.randint(4, 8)
        self.gravity = 0.15
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.life -= 1
        self.size = max(1, self.size * 0.96)
    
    def draw(self, win):
        if self.life <= 0:
            return
        alpha = int(255 * (self.life / 50))
        surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, (*self.color, alpha), (self.size, self.size), int(self.size))
        win.blit(surf, (int(self.x - self.size), int(self.y - self.size)))
    
    def alive(self):
        return self.life > 0


class Toast:
    def __init__(self, message, toast_type="info"):
        self.message = message
        self.type = toast_type
        self.alpha = 255
        self.colors = {
            "success": (34, 197, 94),
            "error": (239, 68, 68),
            "warning": (234, 179, 8),
            "info": (59, 130, 246),
        }
    
    def draw(self, win, x, y):
        if self.alpha <= 0:
            return
        color = self.colors.get(self.type, (100, 100, 120))
        surf = pygame.Surface((350, 45), pygame.SRCALPHA)
        pygame.draw.rect(surf, (0, 0, 0, 80), (0, 4, 350, 45), border_radius=8)
        pygame.draw.rect(surf, (*color, min(240, self.alpha)), (0, 0, 350, 45), border_radius=8)
        text = body_font.render(self.message, True, (255, 255, 255))
        surf.blit(text, (15, 13))
        win.blit(surf, (x, y))
        self.alpha -= 4
    
    def alive(self):
        return self.alpha > 0


# =============================================================================
# АЛГОРИТМЫ
# =============================================================================

def heuristic(p1, p2):
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


def reconstruct_path(end, draw, speed=40):
    path = []
    current = end
    while current.previous:
        path.append(current)
        current = current.previous
    
    for i, node in enumerate(reversed(path)):
        if node.state not in ["start", "end"]:
            node.set_state("path")
        draw()
        pygame.time.delay(speed)
    
    return len(path)


def bfs(draw, grid, start, end, stats, speed=40):
    start_time = time.time()
    queue = Queue()
    queue.put(start)
    start.distance = 0
    visited = {start}
    
    while not queue.empty():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
        
        current = queue.get()
        stats["visited"] += 1
        
        if current == end:
            stats["time"] = time.time() - start_time
            stats["found"] = True
            return reconstruct_path(end, draw, speed)
        
        for neighbor in current.neighbors:
            if neighbor not in visited:
                visited.add(neighbor)
                neighbor.previous = current
                neighbor.distance = current.distance + 1
                queue.put(neighbor)
                stats["explored"] += 1
                if neighbor.state not in ["start", "end"]:
                    neighbor.set_state("open")
        
        if current.state not in ["start", "end"]:
            current.set_state("visited")
        
        draw()
        pygame.time.delay(speed)
    
    stats["time"] = time.time() - start_time
    return False


def dijkstra(draw, grid, start, end, stats, speed=35):
    start_time = time.time()
    open_set = PriorityQueue()
    open_set.put((0, start))
    start.distance = 0
    open_hash = {start}
    
    while not open_set.empty():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
        
        current = open_set.get()[1]
        stats["visited"] += 1
        open_hash.discard(current)
        
        if current == end:
            stats["time"] = time.time() - start_time
            stats["found"] = True
            return reconstruct_path(end, draw, speed)
        
        for neighbor in current.neighbors:
            temp = current.distance + 1
            if temp < neighbor.distance:
                neighbor.distance = temp
                neighbor.previous = current
                if neighbor not in open_hash:
                    open_set.put((neighbor.distance, neighbor))
                    open_hash.add(neighbor)
                    stats["explored"] += 1
                    if neighbor.state not in ["start", "end"]:
                        neighbor.set_state("open")
        
        if current.state not in ["start", "end"]:
            current.set_state("visited")
        
        draw()
        pygame.time.delay(speed)
    
    stats["time"] = time.time() - start_time
    return False


def a_star(draw, grid, start, end, stats, speed=25):
    start_time = time.time()
    count = 0
    open_set = PriorityQueue()
    open_set.put((0, count, start))
    open_hash = {start}
    
    g_score = {node: float("inf") for row in grid for node in row}
    g_score[start] = 0
    f_score = {node: float("inf") for row in grid for node in row}
    f_score[start] = heuristic(start.get_pos(), end.get_pos())
    
    while not open_set.empty():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
        
        current = open_set.get()[2]
        stats["visited"] += 1
        open_hash.discard(current)
        
        if current == end:
            stats["time"] = time.time() - start_time
            stats["found"] = True
            return reconstruct_path(end, draw, speed)
        
        for neighbor in current.neighbors:
            temp_g = g_score[current] + 1
            if temp_g < g_score[neighbor]:
                g_score[neighbor] = temp_g
                f_score[neighbor] = temp_g + heuristic(neighbor.get_pos(), end.get_pos())
                neighbor.previous = current
                if neighbor not in open_hash:
                    count += 1
                    open_set.put((f_score[neighbor], count, neighbor))
                    open_hash.add(neighbor)
                    stats["explored"] += 1
                    if neighbor.state not in ["start", "end"]:
                        neighbor.set_state("open")
        
        if current.state not in ["start", "end"]:
            current.set_state("visited")
        
        draw()
        pygame.time.delay(speed)
    
    stats["time"] = time.time() - start_time
    return False


# =============================================================================
# ГЕНЕРАТОРЫ
# =============================================================================

def generate_random(grid, density, draw, start, end):
    for row in grid:
        for node in row:
            if node != start and node != end:
                if random.random() < density:
                    node.set_state("wall")
    draw()


# =============================================================================
# СОХРАНЕНИЯ
# =============================================================================

def save_map(grid, start, end):
    Path("saves").mkdir(exist_ok=True)
    data = {
        "version": VERSION,
        "timestamp": datetime.now().isoformat(),
        "size": len(grid),
        "nodes": []
    }
    for row in grid:
        for node in row:
            data["nodes"].append({"row": node.row, "col": node.col, "state": node.state})
    path = Path("saves") / f"map_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)
    return True


def load_map(grid, rows):
    saves = list(Path("saves").glob("*.json"))
    if not saves:
        return None, None
    with open(saves[-1], 'r') as f:
        data = json.load(f)
    start = end = None
    for row in grid:
        for node in row:
            node.reset()
    for n in data.get("nodes", []):
        node = grid[n["row"]][n["col"]]
        node.state = n["state"]
        if n["state"] == "start":
            start = node
        elif n["state"] == "end":
            end = node
    return start, end


# =============================================================================
# ОТРИСОВКА
# =============================================================================

def draw_background(win):
    win.fill(COLORS["bg_primary"])


def draw(win, grid, rows, buttons, sliders, stats, selected, toasts, particles):
    draw_background(win)
    
    # Заголовок
    title = title_font.render("Поиск пути", True, COLORS["text_primary"])
    win.blit(title, (GRID_OFFSET_X, 20))
    
    # Статистика справа от заголовка
    if stats["visited"] > 0:
        stats_text = f"Посещено: {stats['visited']} | Длина: {stats['path_length']} | Время: {stats['time']*1000:.0f} мс"
        stats_surf = small_font.render(stats_text, True, COLORS["text_secondary"])
        win.blit(stats_surf, (GRID_OFFSET_X + title.get_width() + 30, 35))
    
    # Легенда под заголовком
    legend_y = 50
    items = [
        (COLORS["node_start"], "A - Старт"),
        (COLORS["node_end"], "B - Финиш"),
        (COLORS["node_wall"], "Стена"),
        (COLORS["node_path"], "Путь"),
    ]
    for i, (color, label) in enumerate(items):
        x = GRID_OFFSET_X + i * 100
        pygame.draw.rect(win, color, (x, legend_y, 18, 18), border_radius=3)
        t = small_font.render(label, True, COLORS["text_secondary"])
        win.blit(t, (x + 24, legend_y))
    
    # Сетка
    grid_rect = pygame.Rect(GRID_OFFSET_X - 5, GRID_OFFSET_Y - 5,
                           GRID_SIZE * CELL_SIZE + 10, GRID_SIZE * CELL_SIZE + 10)
    pygame.draw.rect(win, COLORS["bg_card"], grid_rect, border_radius=12)
    pygame.draw.rect(win, COLORS["grid_line"], grid_rect, 2, border_radius=12)
    
    for row in grid:
        for node in row:
            node.draw(win)
    
    # Сетка линий
    for i in range(GRID_SIZE + 1):
        x = GRID_OFFSET_X + i * CELL_SIZE
        pygame.draw.line(win, COLORS["grid_line"], (x, GRID_OFFSET_Y),
                        (x, GRID_OFFSET_Y + GRID_SIZE * CELL_SIZE), 1)
        y = GRID_OFFSET_Y + i * CELL_SIZE
        pygame.draw.line(win, COLORS["grid_line"], (GRID_OFFSET_X, y),
                        (GRID_OFFSET_X + GRID_SIZE * CELL_SIZE, y), 1)
    
    # Панель управления справа
    panel_x = GRID_OFFSET_X + GRID_SIZE * CELL_SIZE + 30
    
    # Заголовок панели
    panel_title = heading_font.render("Алгоритмы", True, COLORS["text_primary"])
    win.blit(panel_title, (panel_x, 20))
    
    # Кнопки
    for btn in buttons.values():
        btn.draw(win)
    
    # Слайдеры
    for slider in sliders.values():
        slider.draw(win)
    
    # Инструкция внизу
    instr_y = GRID_OFFSET_Y + GRID_SIZE * CELL_SIZE + 20
    instr = [
        "ЛКМ - Поставить A/B или стену",
        "ПКМ - Удалить узел",
        "Зажать ЛКМ - Рисовать стены"
    ]
    for i, text in enumerate(instr):
        t = small_font.render(text, True, COLORS["text_muted"])
        win.blit(t, (GRID_OFFSET_X, instr_y + i * 20))
    
    # Уведомления
    y = HEIGHT - 60
    for toast in toasts[:]:
        toast.draw(win, 20, y)
        if not toast.alive():
            toasts.remove(toast)
        y -= 55
    
    # Частицы
    for p in particles[:]:
        p.update()
        p.draw(win)
        if not p.alive():
            particles.remove(p)
    
    pygame.display.update()


# =============================================================================
# ГЛАВНАЯ ФУНКЦИЯ
# =============================================================================

def main():
    grid = [[Node(i, j, CELL_SIZE) for j in range(GRID_SIZE)] for i in range(GRID_SIZE)]
    
    start = end = None
    selected = "astar"
    stats = {"visited": 0, "explored": 0, "path_length": 0, "time": 0, "found": False}
    
    toasts = []
    particles = []
    
    # Панель управления справа
    panel_x = GRID_OFFSET_X + GRID_SIZE * CELL_SIZE + 30
    
    # Кнопки алгоритмов
    buttons = {
        "bfs": Button(panel_x, 60, 200, 40, "Поиск в ширину"),
        "dijkstra": Button(panel_x, 108, 200, 40, "Дейкстра"),
        "astar": Button(panel_x, 156, 200, 40, "A* Поиск"),
        
        "visualize": Button(panel_x, 230, 200, 50, "▶ Запустить", "success"),
        "clear_path": Button(panel_x, 290, 200, 36, "Очистить путь", "warning"),
        "clear_walls": Button(panel_x, 334, 200, 36, "Удалить стены", "danger"),
        "reset": Button(panel_x, 378, 200, 36, "Сбросить всё"),
        
        "random": Button(panel_x, 440, 200, 36, "🎲 Случайные стены"),
        
        "save": Button(panel_x, 500, 130, 36, "💾 Сохранить"),
        "load": Button(panel_x + 140, 500, 130, 36, "📂 Загрузить"),
        
        "screenshot": Button(panel_x, 544, 200, 36, "📷 Скриншот"),
    }
    
    buttons["astar"].active = True
    
    # Слайдеры
    sliders = {
        "speed": Slider(panel_x, 595, 200, 1, 100, 50, "Скорость"),
        "density": Slider(panel_x, 640, 200, 5, 50, 20, "Плотность %"),
    }
    
    toasts.append(Toast("Готово к работе!", "success"))
    
    running = True
    while running:
        clock.tick(FPS)
        mouse = pygame.mouse.get_pos()
        
        for btn in buttons.values():
            btn.check_hover(mouse)
        
        draw(WIN, grid, GRID_SIZE, buttons, sliders, stats, selected, toasts, particles)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            # Алгоритмы
            for algo in ["bfs", "dijkstra", "astar"]:
                if buttons[algo].clicked(mouse, event):
                    for a in ["bfs", "dijkstra", "astar"]:
                        buttons[a].active = False
                    buttons[algo].active = True
                    selected = algo
                    toasts.append(Toast(f"Выбран: {buttons[algo].text}", "info"))
            
            # Запуск
            if buttons["visualize"].clicked(mouse, event):
                if not start:
                    toasts.append(Toast("Укажите точку A!", "warning"))
                elif not end:
                    toasts.append(Toast("Укажите точку B!", "warning"))
                else:
                    for row in grid:
                        for node in row:
                            node.reset_path()
                    for row in grid:
                        for node in row:
                            node.update_neighbors(grid, GRID_SIZE)
                    
                    stats = {"visited": 0, "explored": 0, "path_length": 0, "time": 0, "found": False}
                    speed = int(101 - sliders["speed"].value)
                    
                    if selected == "bfs":
                        length = bfs(lambda: draw(WIN, grid, GRID_SIZE, buttons, sliders, stats, selected, toasts, particles),
                                    grid, start, end, stats, speed)
                    elif selected == "dijkstra":
                        length = dijkstra(lambda: draw(WIN, grid, GRID_SIZE, buttons, sliders, stats, selected, toasts, particles),
                                         grid, start, end, stats, speed)
                    else:
                        length = a_star(lambda: draw(WIN, grid, GRID_SIZE, buttons, sliders, stats, selected, toasts, particles),
                                       grid, start, end, stats, speed)
                    
                    if length:
                        stats["path_length"] = length
                        toasts.append(Toast(f"Путь найден! Длина: {length}", "success"))
                        particles.append(Particle(end.x + CELL_SIZE//2, end.y + CELL_SIZE//2, COLORS["success"]))
                    else:
                        toasts.append(Toast("Путь не найден!", "error"))
            
            # Очистка
            if buttons["clear_path"].clicked(mouse, event):
                for row in grid:
                    for node in row:
                        if node.state not in ["start", "end", "wall"]:
                            node.reset()
                stats = {"visited": 0, "explored": 0, "path_length": 0, "time": 0, "found": False}
                toasts.append(Toast("Путь очищен", "info"))
            
            if buttons["clear_walls"].clicked(mouse, event):
                for row in grid:
                    for node in row:
                        if node.state == "wall":
                            node.reset()
                toasts.append(Toast("Стены удалены", "info"))
            
            if buttons["reset"].clicked(mouse, event):
                start = end = None
                grid = [[Node(i, j, CELL_SIZE) for j in range(GRID_SIZE)] for i in range(GRID_SIZE)]
                stats = {"visited": 0, "explored": 0, "path_length": 0, "time": 0, "found": False}
                toasts.append(Toast("Всё сброшено", "info"))
            
            # Генераторы
            if buttons["random"].clicked(mouse, event):
                density = sliders["density"].value / 100
                generate_random(grid, density,
                               lambda: draw(WIN, grid, GRID_SIZE, buttons, sliders, stats, selected, toasts, particles),
                               start, end)
                toasts.append(Toast(f"Стены: {int(density*100)}%", "info"))
            
            # Сохранения
            if buttons["save"].clicked(mouse, event):
                if save_map(grid, start, end):
                    toasts.append(Toast("Сохранено!", "success"))
            
            if buttons["load"].clicked(mouse, event):
                s, e = load_map(grid, GRID_SIZE)
                if s:
                    start, end = s, e
                    toasts.append(Toast("Загружено!", "success"))
                else:
                    toasts.append(Toast("Нет сохранений", "warning"))
            
            # Скриншот
            if buttons["screenshot"].clicked(mouse, event):
                pygame.image.save(WIN, f"saves/screen_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
                toasts.append(Toast("Скриншот!", "success"))
            
            # Слайдеры
            for slider in sliders.values():
                slider.update(mouse, event)
            
            # Клик по сетке
            if event.type == pygame.MOUSEBUTTONDOWN:
                x, y = mouse
                if GRID_OFFSET_X <= x < GRID_OFFSET_X + GRID_SIZE * CELL_SIZE:
                    if GRID_OFFSET_Y <= y < GRID_OFFSET_Y + GRID_SIZE * CELL_SIZE:
                        col = (x - GRID_OFFSET_X) // CELL_SIZE
                        row = (y - GRID_OFFSET_Y) // CELL_SIZE
                        
                        if 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE:
                            node = grid[row][col]
                            
                            if event.button == 1:  # ЛКМ
                                if not start and node != end:
                                    start = node
                                    node.set_state("start")
                                    particles.append(Particle(node.x + CELL_SIZE//2, node.y + CELL_SIZE//2, COLORS["node_start"]))
                                    toasts.append(Toast("Точка A!", "success"))
                                elif not end and node != start:
                                    end = node
                                    node.set_state("end")
                                    particles.append(Particle(node.x + CELL_SIZE//2, node.y + CELL_SIZE//2, COLORS["node_end"]))
                                    toasts.append(Toast("Точка B!", "success"))
                                elif node not in [start, end]:
                                    node.set_state("wall")
                            
                            elif event.button == 3:  # ПКМ
                                if node == start:
                                    start = None
                                elif node == end:
                                    end = None
                                node.reset()
            
            # Рисование зажатой кнопкой
            if pygame.mouse.get_pressed()[0]:
                x, y = mouse
                if GRID_OFFSET_X <= x < GRID_OFFSET_X + GRID_SIZE * CELL_SIZE:
                    if GRID_OFFSET_Y <= y < GRID_OFFSET_Y + GRID_SIZE * CELL_SIZE:
                        col = (x - GRID_OFFSET_X) // CELL_SIZE
                        row = (y - GRID_OFFSET_Y) // CELL_SIZE
                        if 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE:
                            node = grid[row][col]
                            if node not in [start, end]:
                                node.set_state("wall")
    
    pygame.quit()


if __name__ == "__main__":
    main()
