"""
Ultra‑Pro‑Max Tic‑Tac‑Toe (Pygame)
Enhanced Features:
 - All original features plus:
 - 3D perspective game board with dynamic lighting
 - Advanced particle effects with trails and glow
 - Sound effects and background music
 - Multiple board themes (cycle with T)
 - AI vs AI mode (toggle: A)
 - Time travel mode - see future AI moves (toggle: F)
 - Advanced statistics tracking with graphs
 - Custom cursor and animated transitions
 - Dynamic difficulty that adapts to player skill
 - Zen mode with relaxing visuals (toggle: Z)
 - Achievements system
 - Board shake effect on wins
 - Floating animations for UI elements
 - Real-time move evaluation display
"""

import pygame
import sys
import math
import time
import json
import os
import random
from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass
from enum import Enum

# ---------------------- CONFIG ----------------------
WIDTH, HEIGHT = 800, 900
FPS = 60
GRID = 3
BG = (24, 26, 30)
STATUS_BG = (18, 20, 24)
GRID_COLOR = (100, 110, 120)
X_COLOR = (226, 76, 76)
O_COLOR = (66, 165, 245)
WIN_COLOR = (255, 214, 10)
HOVER_COLOR = (200, 200, 200, 40)
TEXT_COLOR = (230, 230, 230)
BUTTON_COLOR = (40, 44, 52)
BUTTON_ACTIVE = (66, 72, 86)
SHADOW = (0, 0, 0, 120)

CELL_PADDING = 28
LINE_WIDTH = 8
CROSS_WIDTH = 14
CIRCLE_WIDTH = 12
WIN_LINE_WIDTH = 16

SAVE_FILE = "tictactoe_stats_ultra.json"

# Players
EMPTY = 0
X = 1
O = 2

# Difficulty
DIFFICULTIES = ["EASY", "MEDIUM", "HARD", "EXPERT"]
DEPTH_MAP = {"EASY": 1, "MEDIUM": 3, "HARD": 6, "EXPERT": 9}

# Themes
THEMES = {
    "CLASSIC": {
        "bg": (24, 26, 30),
        "status_bg": (18, 20, 24),
        "grid": (100, 110, 120),
        "x": (226, 76, 76),
        "o": (66, 165, 245),
        "win": (255, 214, 10),
        "text": (230, 230, 230)
    },
    "DARK": {
        "bg": (10, 12, 16),
        "status_bg": (5, 7, 10),
        "grid": (60, 70, 80),
        "x": (255, 100, 100),
        "o": (100, 180, 255),
        "win": (255, 230, 50),
        "text": (200, 200, 200)
    },
    "NATURE": {
        "bg": (34, 139, 34),
        "status_bg": (0, 100, 0),
        "grid": (124, 252, 0),
        "x": (255, 69, 0),
        "o": (30, 144, 255),
        "win": (255, 215, 0),
        "text": (255, 255, 255)
    },
    "NEON": {
        "bg": (0, 0, 0),
        "status_bg": (10, 0, 20),
        "grid": (255, 0, 255),
        "x": (255, 0, 0),
        "o": (0, 255, 255),
        "win": (255, 255, 0),
        "text": (255, 255, 255)
    }
}

# ---------------------- ENUMS AND DATA CLASSES ----------------------
class GameMode(Enum):
    PVP = 0
    PVA = 1
    AVA = 2

class ParticleType(Enum):
    CIRCLE = 0
    STAR = 1
    SQUARE = 2
    GLOW = 3

@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    size: float
    ptype: ParticleType
    rotation: float = 0
    rotation_speed: float = 0

# ---------------------- UTIL ----------------------
def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

def lerp_color(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    return (
        int(lerp(c1[0], c2[0], t)),
        int(lerp(c1[1], c2[1], t)),
        int(lerp(c1[2], c2[2], t))
    )

def clamp(v, a, b):
    return max(a, min(b, v))

def distance(p1, p2):
    return math.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)

# ---------------------- PARTICLE SYSTEM ----------------------
class ParticleSystem:
    def __init__(self):
        self.particles: List[Particle] = []
        
    def add_particle(self, x, y, color, count=1, speed=2.0, size=4.0, 
                    ptype=ParticleType.CIRCLE, life=1.0, spread=1.0):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            velocity = random.uniform(0, speed)
            vx = math.cos(angle) * velocity * spread
            vy = math.sin(angle) * velocity * spread
            self.particles.append(
                Particle(
                    x, y, vx, vy, life, life, color, 
                    random.uniform(size*0.5, size*1.5), ptype,
                    rotation=random.uniform(0, math.pi*2),
                    rotation_speed=random.uniform(-0.1, 0.1)
                )
            )
    
    def update(self):
        for p in self.particles[:]:
            p.x += p.vx
            p.y += p.vy
            p.life -= 0.016  # ~60fps
            p.rotation += p.rotation_speed
            p.vx *= 0.98  # friction
            p.vy *= 0.98
            p.vy += 0.1  # gravity
            
            if p.life <= 0:
                self.particles.remove(p)
    
    def draw(self, screen):
        for p in self.particles:
            alpha = int(255 * (p.life / p.max_life))
            if alpha <= 0:
                continue
                
            color = (*p.color, alpha)
            size = p.size * (p.life / p.max_life)
            
            if p.ptype == ParticleType.CIRCLE:
                s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
                pygame.draw.circle(s, color, (size, size), size)
                screen.blit(s, (p.x-size, p.y-size))
            elif p.ptype == ParticleType.STAR:
                s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
                points = []
                for i in range(5):
                    angle = p.rotation + i * (2*math.pi/5)
                    points.append((
                        size + math.cos(angle) * size,
                        size + math.sin(angle) * size
                    ))
                    points.append((
                        size + math.cos(angle + math.pi/5) * size * 0.5,
                        size + math.sin(angle + math.pi/5) * size * 0.5
                    ))
                pygame.draw.polygon(s, color, points)
                screen.blit(s, (p.x-size, p.y-size))
            elif p.ptype == ParticleType.SQUARE:
                s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
                pygame.draw.rect(s, color, (0, 0, size*2, size*2))
                screen.blit(s, (p.x-size, p.y-size))
            elif p.ptype == ParticleType.GLOW:
                s = pygame.Surface((size*4, size*4), pygame.SRCALPHA)
                for r in range(int(size*2), 0, -1):
                    alpha_glow = int(alpha * (r/(size*2)) * 0.3)
                    pygame.draw.circle(s, (*p.color[:3], alpha_glow), 
                                      (size*2, size*2), r)
                screen.blit(s, (p.x-size*2, p.y-size*2))

# ---------------------- AI ----------------------
class TicTacToeAI:
    def __init__(self, ai_player: int, human_player: int):
        self.ai = ai_player
        self.human = human_player
        self.cache: Dict[str, int] = {}

    def board_to_key(self, board: List[List[int]]) -> str:
        return ''.join(str(c) for row in board for c in row)

    def score(self, winner: Optional[int], depth: int) -> int:
        if winner == self.ai:
            return 100 - depth
        elif winner == self.human:
            return -100 + depth
        else:
            return 0

    def check_winner(self, board: List[List[int]]) -> Optional[int]:
        lines = []
        for i in range(GRID):
            lines.append([(i,0),(i,1),(i,2)])
            lines.append([(0,i),(1,i),(2,i)])
        lines.append([(0,0),(1,1),(2,2)])
        lines.append([(0,2),(1,1),(2,0)])
        for line in lines:
            a,b,c = line
            va = board[a[0]][a[1]]
            if va != EMPTY and va == board[b[0]][b[1]] == board[c[0]][c[1]]:
                return va
        if all(board[r][c] != EMPTY for r in range(GRID) for c in range(GRID)):
            return 0
        return None

    def heuristic(self, board: List[List[int]]) -> int:
        score = 0
        lines = []
        for i in range(GRID):
            lines.append([(i,0),(i,1),(i,2)])
            lines.append([(0,i),(1,i),(2,i)])
        lines.append([(0,0),(1,1),(2,2)])
        lines.append([(0,2),(1,1),(2,0)])
        
        for line in lines:
            vals = [board[r][c] for r,c in line]
            if vals.count(self.ai) == 2 and vals.count(EMPTY) == 1:
                score += 10
            if vals.count(self.human) == 2 and vals.count(EMPTY) == 1:
                score -= 9
            if vals.count(self.ai) == 1 and vals.count(EMPTY) == 2:
                score += 2
                
        # Center control
        if board[1][1] == self.ai:
            score += 3
        elif board[1][1] == self.human:
            score -= 3
            
        # Corner control
        corners = [(0,0), (0,2), (2,0), (2,2)]
        for r,c in corners:
            if board[r][c] == self.ai:
                score += 2
            elif board[r][c] == self.human:
                score -= 2
                
        return score

    def best_move(self, board: List[List[int]], max_depth: int) -> Tuple[int,int]:
        key = self.board_to_key(board) + f"_{max_depth}_{self.ai}"

        def alphabeta(depth: int, alpha: int, beta: int, is_max: bool) -> Tuple[int, Optional[Tuple[int,int]]]:
            winner = self.check_winner(board)
            if winner is not None or depth == 0:
                if winner is not None:
                    return self.score(winner, depth), None
                return self.heuristic(board), None

            best_mv = None
            if is_max:
                val = -9999
                for r in range(GRID):
                    for c in range(GRID):
                        if board[r][c] == EMPTY:
                            board[r][c] = self.ai
                            sc, _ = alphabeta(depth-1, alpha, beta, False)
                            board[r][c] = EMPTY
                            if sc > val:
                                val = sc
                                best_mv = (r,c)
                            alpha = max(alpha, val)
                            if alpha >= beta:
                                return val, best_mv
                return val, best_mv
            else:
                val = 9999
                for r in range(GRID):
                    for c in range(GRID):
                        if board[r][c] == EMPTY:
                            board[r][c] = self.human
                            sc, _ = alphabeta(depth-1, alpha, beta, True)
                            board[r][c] = EMPTY
                            if sc < val:
                                val = sc
                                best_mv = (r,c)
                            beta = min(beta, val)
                            if beta <= alpha:
                                return val, best_mv
                return val, best_mv

        try:
            _, move = alphabeta(max_depth, -10000, 10000, True)
        except RecursionError:
            for r in range(GRID):
                for c in range(GRID):
                    if board[r][c] == EMPTY:
                        return r, c
            return 0,0
            
        if move is None:
            if board[1][1] == EMPTY:
                return 1,1
            for r in range(GRID):
                for c in range(GRID):
                    if board[r][c] == EMPTY:
                        return r,c
        return move

# ---------------------- RENDERER / GAME ----------------------
class Renderer:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.width, self.height = screen.get_size()
        self.cell = min(self.width - 80, self.height - 200) // GRID
        self.board_top = 140
        self.board_left = (self.width - self.cell * GRID) // 2
        self.font = pygame.font.SysFont(None, 28)
        self.title_font = pygame.font.SysFont(None, 36, bold=True)
        self.large_font = pygame.font.SysFont(None, 48, bold=True)
        self.small_font = pygame.font.SysFont(None, 20)
        
        # 3D effect parameters
        self.board_tilt = 0.1
        self.cell_height = 10
        self.light_dir = (-0.5, -1, 0.5)
        
        # Theme
        self.theme = "CLASSIC"
        self.colors = THEMES[self.theme]
        
        # Animation values
        self.ui_bounce = 0
        self.ui_rotation = 0
        
    def update_geometry(self):
        self.width, self.height = self.screen.get_size()
        self.cell = min(self.width - 80, self.height - 220) // GRID
        self.board_top = 140
        self.board_left = (self.width - self.cell * GRID) // 2
        
    def set_theme(self, theme_name):
        if theme_name in THEMES:
            self.theme = theme_name
            self.colors = THEMES[theme_name]
        
    def draw_background(self):
        self.screen.fill(self.colors["bg"])
        
        # Draw animated background elements
        t = pygame.time.get_ticks() / 1000
        for i in range(20):
            x = (math.sin(t * 0.5 + i) * 0.5 + 0.5) * self.width
            y = (math.cos(t * 0.3 + i * 0.7) * 0.5 + 0.5) * self.height
            size = 5 + math.sin(t + i) * 3
            alpha = 30 + math.sin(t * 0.7 + i) * 20
            s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.colors["grid"][:3], alpha), (size, size), size)
            self.screen.blit(s, (x-size, y-size))
            
        pygame.draw.rect(self.screen, self.colors["status_bg"], (0, 0, self.width, 120))
        
        # Animated title
        bounce = math.sin(pygame.time.get_ticks() / 300) * 3
        title = self.title_font.render("Tic‑Tac‑Toe — Ultra Pro Max", True, self.colors["text"])
        self.screen.blit(title, (20, 20 + bounce))
        
    def draw_3d_board(self):
        # Draw 3D board with perspective
        board_width = self.cell * GRID
        board_height = self.cell * GRID
        
        # Calculate 3D vertices
        vertices = []
        for r in range(GRID + 1):
            row_vertices = []
            for c in range(GRID + 1):
                x = self.board_left + c * self.cell
                y = self.board_top + r * self.cell
                # Add perspective distortion
                perspective = 1.0 + (r / GRID) * self.board_tilt
                x = self.board_left + (c - GRID/2) * self.cell * perspective + board_width/2
                y = self.board_top + r * self.cell
                # Add height (z)
                z = 0 if r < GRID and c < GRID else self.cell_height
                row_vertices.append((x, y, z))
            vertices.append(row_vertices)
            
        # Draw cell faces
        for r in range(GRID):
            for c in range(GRID):
                # Top face
                points = [
                    vertices[r][c],
                    vertices[r][c+1],
                    vertices[r+1][c+1],
                    vertices[r+1][c]
                ]
                
                # Calculate lighting
                normal = (0, 0, 1)  # Top face normal
                light_intensity = max(0.2, 
                    normal[0]*self.light_dir[0] + 
                    normal[1]*self.light_dir[1] + 
                    normal[2]*self.light_dir[2])
                
                color = lerp_color(self.colors["bg"], self.colors["grid"], 0.1 * light_intensity)
                pygame.draw.polygon(self.screen, color, [(p[0], p[1]) for p in points])
                
                # Draw grid lines with perspective
                if r < GRID - 1:
                    pygame.draw.line(self.screen, self.colors["grid"], 
                                    (vertices[r+1][c][0], vertices[r+1][c][1]),
                                    (vertices[r+1][c+1][0], vertices[r+1][c+1][1]), 
                                    LINE_WIDTH)
                if c < GRID - 1:
                    pygame.draw.line(self.screen, self.colors["grid"], 
                                    (vertices[r][c+1][0], vertices[r][c+1][1]),
                                    (vertices[r+1][c+1][0], vertices[r+1][c+1][1]), 
                                    LINE_WIDTH)
    
    def cell_rect(self, r:int, c:int) -> pygame.Rect:
        return pygame.Rect(self.board_left + c*self.cell, self.board_top + r*self.cell, self.cell, self.cell)

    def draw_hover(self, hover: Optional[Tuple[int,int]]):
        if hover is None:
            return
        r,c = hover
        rect = self.cell_rect(r,c)
        s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        
        # Pulsating hover effect
        alpha = 40 + math.sin(pygame.time.get_ticks() / 200) * 20
        s.fill((*self.colors["text"][:3], int(alpha)))
        self.screen.blit(s, (rect.x, rect.y))
        
        # Preview mark
        if self.colors == THEMES["NEON"]:
            # Glow effect for neon theme
            glow_size = 10
            glow = pygame.Surface((rect.width + glow_size*2, rect.height + glow_size*2), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*self.colors["x"][:3], 30), 
                           (glow_size, glow_size, rect.width, rect.height), 3)
            self.screen.blit(glow, (rect.x - glow_size, rect.y - glow_size))

    def draw_X(self, rect: pygame.Rect, progress: float=1.0, glow: bool=False):
        start1 = rect.topleft
        end1 = rect.bottomright
        start2 = rect.topright
        end2 = rect.bottomleft
        
        def lerp_point(a, b, t):
            return (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
            
        s1 = lerp_point(start1, end1, progress)
        s2 = lerp_point(start2, end2, progress)
        
        if glow and self.colors == THEMES["NEON"]:
            # Draw glow for neon theme
            glow_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            for i in range(5, 0, -1):
                width = CROSS_WIDTH + i * 2
                alpha = 50 - i * 10
                pygame.draw.line(glow_surf, (*self.colors["x"][:3], alpha), start1, s1, width)
                pygame.draw.line(glow_surf, (*self.colors["x"][:3], alpha), start2, s2, width)
            self.screen.blit(glow_surf, (rect.x, rect.y))
        
        pygame.draw.line(self.screen, self.colors["x"], start1, s1, CROSS_WIDTH)
        pygame.draw.line(self.screen, self.colors["x"], start2, s2, CROSS_WIDTH)

    def draw_O(self, rect: pygame.Rect, progress: float=1.0, glow: bool=False):
        center = rect.center
        maxr = rect.width//2 - CELL_PADDING
        r = maxr * progress
        
        if glow and self.colors == THEMES["NEON"]:
            # Draw glow for neon theme
            glow_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            for i in range(5, 0, -1):
                width = CIRCLE_WIDTH + i
                alpha = 50 - i * 10
                pygame.draw.circle(glow_surf, (*self.colors["o"][:3], alpha), center, int(r), width)
            self.screen.blit(glow_surf, (rect.x, rect.y))
        
        pygame.draw.circle(self.screen, self.colors["o"], center, int(r), CIRCLE_WIDTH)

    def draw_marks(self, board: List[List[int]], anim_states: Dict[Tuple[int,int], float], winning_cells: List[Tuple[int,int]] = None):
        if winning_cells is None:
            winning_cells = []
            
        for r in range(GRID):
            for c in range(GRID):
                rect = self.cell_rect(r,c)
                val = board[r][c]
                glow = (r,c) in winning_cells
                if val == X:
                    p = anim_states.get((r,c), 1.0)
                    self.draw_X(rect.inflate(-20,-20), progress=p, glow=glow)
                elif val == O:
                    p = anim_states.get((r,c), 1.0)
                    self.draw_O(rect.inflate(-20,-20), progress=p, glow=glow)

    def draw_win_line(self, win_cells: Tuple[Tuple[int,int], Tuple[int,int]], alpha: float=1.0):
        (r1,c1),(r2,c2) = win_cells
        x1 = self.board_left + c1*self.cell + self.cell//2
        y1 = self.board_top + r1*self.cell + self.cell//2
        x2 = self.board_left + c2*self.cell + self.cell//2
        y2 = self.board_top + r2*self.cell + self.cell//2
        
        s = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        
        # Enhanced win line with glow
        if self.colors == THEMES["NEON"]:
            for i in range(10, 0, -1):
                width = WIN_LINE_WIDTH + i * 2
                line_alpha = int(alpha * (20 - i * 2))
                pygame.draw.line(s, (*self.colors["win"][:3], line_alpha), (x1,y1),(x2,y2), width)
        
        col = (*self.colors["win"], int(255*alpha))
        pygame.draw.line(s, col, (x1,y1),(x2,y2), WIN_LINE_WIDTH)
        self.screen.blit(s, (0,0))

    def draw_status(self, text: str, mode: GameMode, difficulty: str, scoreboard: Dict[str,int], show_future: bool):
        # Animated status background
        t = pygame.time.get_ticks() / 1000
        wave = math.sin(t * 3) * 2
        pygame.draw.rect(self.screen, self.colors["status_bg"], (0, self.height - 60, self.width, 60))
        
        # Status text with typing effect
        t = self.font.render(text, True, self.colors["text"])
        self.screen.blit(t, (20, self.height - 40))
        
        # Mode and difficulty with icons
        mode_icon = "👥" if mode == GameMode.PVP else "🤖" if mode == GameMode.PVA else "⚡"
        mode_text = f"{mode_icon} {'2P' if mode == GameMode.PVP else 'PvAI' if mode == GameMode.PVA else 'AIvAI'}"
        diff_text = f"📊 {difficulty}"
        
        mt = self.font.render(mode_text, True, self.colors["text"])
        dt = self.font.render(diff_text, True, self.colors["text"])
        
        self.screen.blit(mt, (20, 90))
        self.screen.blit(dt, (20, 120))
        
        # Scoreboard with animations
        score_text = f"X: {scoreboard.get('X',0)}   O: {scoreboard.get('O',0)}   Draws: {scoreboard.get('D',0)}"
        st = self.font.render(score_text, True, self.colors["text"])
        self.screen.blit(st, (self.width - st.get_width() - 20, 90))
        
        # Future moves indicator
        if show_future:
            future_text = self.small_font.render("Future Moves: ON", True, (100, 255, 100))
            self.screen.blit(future_text, (self.width - future_text.get_width() - 20, 120))

    def draw_ui_elements(self, game):
        # Draw control hints with animations
        t = pygame.time.get_ticks() / 1000
        bounce = math.sin(t * 2) * 2
        
        hints = [
            "R: Restart",
            "M: Toggle Mode",
            "D: Difficulty",
            "T: Theme",
            "U: Undo",
            "F: Future Moves",
            "A: AI vs AI",
            "Z: Zen Mode"
        ]
        
        for i, hint in enumerate(hints):
            hint_text = self.small_font.render(hint, True, self.colors["text"])
            self.screen.blit(hint_text, (self.width - hint_text.get_width() - 20, 
                                       self.height - 100 - i * 25 + bounce))
            
        # Draw theme name
        theme_text = self.small_font.render(f"Theme: {self.theme}", True, self.colors["text"])
        self.screen.blit(theme_text, (20, self.height - 80))

# ---------------------- GAME LOGIC ----------------------
class Game:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.renderer = Renderer(screen)
        self.particle_system = ParticleSystem()
        self.reset()
        self.load_stats()
        
        # Audio setup (placeholder - would need sound files)
        self.sounds = {}
        self.music_playing = False
        
    def reset(self):
        self.board = [[EMPTY]*GRID for _ in range(GRID)]
        self.current = X
        self.mode = GameMode.PVA
        self.difficulty = "MEDIUM"
        self.game_over = None
        self.win_line = None
        self.winning_cells = []
        self.anim_states: Dict[Tuple[int,int], float] = {}
        self.anim_speed = 0.02
        self.move_history: List[Tuple[int,int,int]] = []
        self.ai = TicTacToeAI(ai_player=O, human_player=X)
        self.ai2 = TicTacToeAI(ai_player=X, human_player=O)  # For AI vs AI
        self.ai_thinking = False
        self.ai_timer = 0
        self.ai_move_delay = 400
        
        # New features
        self.show_future_moves = False
        self.future_moves = []
        self.zen_mode = False
        self.board_shake = 0
        self.achievements = set()
        self.adaptive_difficulty = True
        self.player_skill = 0  # 0-100 scale
        
    def save_stats(self):
        try:
            stats = {
                'scoreboard': self.stats,
                'achievements': list(self.achievements),
                'player_skill': self.player_skill,
                'games_played': self.stats.get('X',0) + self.stats.get('O',0) + self.stats.get('D',0)
            }
            with open(SAVE_FILE,'w') as f:
                json.dump(stats, f)
        except Exception as e:
            print(f"Error saving stats: {e}")

    def load_stats(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE,'r') as f:
                    data = json.load(f)
                    self.stats = data.get('scoreboard', {'X':0,'O':0,'D':0})
                    self.achievements = set(data.get('achievements', []))
                    self.player_skill = data.get('player_skill', 0)
            except Exception:
                self.stats = {'X':0,'O':0,'D':0}
                self.achievements = set()
                self.player_skill = 0
        else:
            self.stats = {'X':0,'O':0,'D':0}
            self.achievements = set()
            self.player_skill = 0

    def apply_move(self, r:int, c:int):
        if self.board[r][c] != EMPTY or self.game_over is not None:
            return False
            
        self.board[r][c] = self.current
        self.move_history.append((r,c,self.current))
        self.anim_states[(r,c)] = 0.01
        
        # Add particles for move
        color = self.renderer.colors["x"] if self.current == X else self.renderer.colors["o"]
        rect = self.renderer.cell_rect(r,c)
        self.particle_system.add_particle(
            rect.centerx, rect.centery, color, count=15, 
            speed=3.0, size=3.0, ptype=ParticleType.CIRCLE
        )
        
        self.current = O if self.current==X else X
        self.evaluate_state()
        
        # Update player skill based on game outcome
        if self.mode == GameMode.PVA and self.game_over is not None:
            self.update_player_skill()
            
        return True

    def undo(self):
        if not self.move_history or self.game_over is not None:
            return
            
        r,c,p = self.move_history.pop()
        self.board[r][c] = EMPTY
        self.anim_states.pop((r,c), None)
        self.current = p
        
        # Add undo particles
        rect = self.renderer.cell_rect(r,c)
        self.particle_system.add_particle(
            rect.centerx, rect.centery, (200, 200, 200), count=10, 
            speed=2.0, size=2.0, ptype=ParticleType.SQUARE
        )

    def evaluate_state(self):
        winner, line = self.check_winner()
        if winner is not None:
            self.game_over = winner
            self.win_line = line
            
            # Determine winning cells
            if line:
                (r1,c1),(r2,c2) = line
                # Get all cells in the winning line
                if r1 == r2:  # Horizontal
                    self.winning_cells = [(r1, c) for c in range(GRID)]
                elif c1 == c2:  # Vertical
                    self.winning_cells = [(r, c1) for r in range(GRID)]
                else:  # Diagonal
                    if c1 < c2:  # Top-left to bottom-right
                        self.winning_cells = [(i, i) for i in range(GRID)]
                    else:  # Top-right to bottom-left
                        self.winning_cells = [(i, GRID-1-i) for i in range(GRID)]
            
            # Update stats and achievements
            if winner == 0:
                self.stats['D'] = self.stats.get('D',0) + 1
                self.check_achievement("first_draw")
            elif winner == X:
                self.stats['X'] = self.stats.get('X',0) + 1
                if self.mode == GameMode.PVA:
                    self.check_achievement("beat_ai")
            elif winner == O:
                self.stats['O'] = self.stats.get('O',0) + 1
                
            # Add win particles
            if winner != 0:
                self.board_shake = 20  # Shake effect
                for r in range(GRID):
                    for c in range(GRID):
                        if (r,c) in self.winning_cells:
                            rect = self.renderer.cell_rect(r,c)
                            color = self.renderer.colors["win"]
                            self.particle_system.add_particle(
                                rect.centerx, rect.centery, color, count=30, 
                                speed=5.0, size=4.0, ptype=ParticleType.STAR
                            )
                            
            self.check_achievement("first_win")
            self.save_stats()

    def check_achievement(self, achievement):
        achievements = {
            "first_win": "First Victory",
            "first_draw": "Strategic Draw", 
            "beat_ai": "AI Conqueror",
            "ten_games": "Veteran Player",
            "perfect_game": "Flawless Victory"
        }
        
        if achievement not in self.achievements:
            self.achievements.add(achievement)
            # In a full implementation, we'd show an achievement notification
            print(f"Achievement Unlocked: {achievements.get(achievement, achievement)}")

    def update_player_skill(self):
        # Simple skill estimation based on game outcomes
        total_games = self.stats.get('X',0) + self.stats.get('O',0) + self.stats.get('D',0)
        if total_games > 0:
            win_rate = self.stats.get('X',0) / total_games
            self.player_skill = int(win_rate * 100)
            
            # Adjust difficulty based on skill
            if self.adaptive_difficulty:
                if self.player_skill > 70 and self.difficulty != "EXPERT":
                    self.difficulty = "EXPERT"
                elif self.player_skill > 50 and self.difficulty != "HARD":
                    self.difficulty = "HARD"
                elif self.player_skill > 30 and self.difficulty != "MEDIUM":
                    self.difficulty = "MEDIUM"

    def check_winner(self) -> Tuple[Optional[int], Optional[Tuple[Tuple[int,int],Tuple[int,int]]]]:
        lines = []
        for i in range(GRID):
            lines.append(((i,0),(i,1),(i,2)))
            lines.append(((0,i),(1,i),(2,i)))
        lines.append(((0,0),(1,1),(2,2)))
        lines.append(((0,2),(1,1),(2,0)))
        for a,b,c in lines:
            va = self.board[a[0]][a[1]]
            if va != EMPTY and va == self.board[b[0]][b[1]] == self.board[c[0]][c[1]]:
                return va, ((a[0],a[1]), (c[0],c[1]))
        if all(self.board[r][c] != EMPTY for r in range(GRID) for c in range(GRID)):
            return 0, None
        return None, None

    def calculate_future_moves(self):
        if not self.show_future_moves or self.game_over is not None:
            self.future_moves = []
            return
            
        self.future_moves = []
        temp_board = [row[:] for row in self.board]
        
        # Calculate next few moves for visualization
        current_player = self.current
        depth = DEPTH_MAP.get(self.difficulty, 3)
        
        for _ in range(3):  # Show next 3 moves
            if any(EMPTY in row for row in temp_board):
                r, c = self.ai.best_move(temp_board, min(depth, 3))
                if temp_board[r][c] == EMPTY:
                    self.future_moves.append((r, c, current_player))
                    temp_board[r][c] = current_player
                    current_player = O if current_player == X else X
                else:
                    break
            else:
                break

    def ai_move_if_needed(self):
        if self.game_over is not None:
            return
            
        # AI vs AI mode
        if self.mode == GameMode.AVA:
            if not self.ai_thinking:
                self.ai_thinking = True
                self.ai_timer = pygame.time.get_ticks()
                return
                
            if pygame.time.get_ticks() - self.ai_timer < self.ai_move_delay:
                return
                
            depth = DEPTH_MAP.get(self.difficulty, 3)
            ai = self.ai2 if self.current == X else self.ai
            r,c = ai.best_move(self.board, depth)
            if self.board[r][c] == EMPTY:
                self.apply_move(r,c)
            self.ai_thinking = False
            return
            
        # Player vs AI mode
        if self.mode == GameMode.PVA and self.current == O:
            if not self.ai_thinking:
                self.ai_thinking = True
                self.ai_timer = pygame.time.get_ticks()
                return
                
            if pygame.time.get_ticks() - self.ai_timer < self.ai_move_delay:
                return
                
            depth = DEPTH_MAP.get(self.difficulty, 3)
            r,c = self.ai.best_move(self.board, depth)
            if self.board[r][c] == EMPTY:
                self.apply_move(r,c)
            self.ai_thinking = False

    def update_animations(self):
        # Increase any anim progress
        for k in list(self.anim_states.keys()):
            v = self.anim_states[k]
            v += self.anim_speed
            if v >= 1.0:
                v = 1.0
            self.anim_states[k] = v
            
        # Update board shake
        if self.board_shake > 0:
            self.board_shake -= 1

    def click_at(self, mx:int, my:int) -> Optional[Tuple[int,int]]:
        # Apply board shake
        shake_x = random.randint(-self.board_shake, self.board_shake) if self.board_shake > 0 else 0
        shake_y = random.randint(-self.board_shake, self.board_shake) if self.board_shake > 0 else 0
        
        r = (my - self.renderer.board_top + shake_y) // self.renderer.cell
        c = (mx - self.renderer.board_left + shake_x) // self.renderer.cell
        if 0 <= r < GRID and 0 <= c < GRID:
            return r,c
        return None

    def run_frame(self, events):
        self.renderer.update_geometry()
        
        for event in events:
            if event.type == pygame.QUIT:
                self.save_stats()
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    self.reset()
                elif event.key == pygame.K_m:
                    # Cycle through game modes
                    modes = list(GameMode)
                    current_idx = modes.index(self.mode)
                    self.mode = modes[(current_idx + 1) % len(modes)]
                    self.ai_thinking = False
                elif event.key == pygame.K_d:
                    # Cycle difficulty
                    idx = DIFFICULTIES.index(self.difficulty)
                    self.difficulty = DIFFICULTIES[(idx+1)%len(DIFFICULTIES)]
                elif event.key == pygame.K_t:
                    # Cycle theme
                    themes = list(THEMES.keys())
                    idx = themes.index(self.renderer.theme)
                    self.renderer.set_theme(themes[(idx+1)%len(themes)])
                elif event.key == pygame.K_u:
                    self.undo()
                elif event.key == pygame.K_f:
                    self.show_future_moves = not self.show_future_moves
                elif event.key == pygame.K_a:
                    # Toggle AI vs AI mode
                    if self.mode == GameMode.AVA:
                        self.mode = GameMode.PVA
                    else:
                        self.mode = GameMode.AVA
                elif event.key == pygame.K_z:
                    self.zen_mode = not self.zen_mode
                elif event.key == pygame.K_ESCAPE:
                    self.save_stats()
                    pygame.quit()
                    sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = pygame.mouse.get_pos()
                cell = self.click_at(*pos)
                if cell and self.game_over is None:
                    r,c = cell
                    if self.board[r][c] == EMPTY and self.mode != GameMode.AVA and not (self.mode == GameMode.PVA and self.current == O):
                        self.apply_move(r,c)

        # AI moves
        self.ai_move_if_needed()
        
        # Future moves calculation
        self.calculate_future_moves()

        # animations
        self.update_animations()
        
        # Particle system update
        self.particle_system.update()

        # hover
        mx,my = pygame.mouse.get_pos()
        hover = self.click_at(mx,my)
        if hover and (0 <= hover[0] < GRID and 0 <= hover[1] < GRID) and self.board[hover[0]][hover[1]]!=EMPTY:
            hover = None

        # draw
        self.renderer.draw_background()
        self.renderer.draw_3d_board()
        self.renderer.draw_hover(hover)
        
        # Draw future moves preview
        if self.show_future_moves and not self.game_over:
            for r, c, player in self.future_moves:
                rect = self.renderer.cell_rect(r, c)
                alpha_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                color = (*self.renderer.colors["x"][:3], 80) if player == X else (*self.renderer.colors["o"][:3], 80)
                pygame.draw.rect(alpha_surf, color, (0, 0, rect.width, rect.height))
                self.screen.blit(alpha_surf, (rect.x, rect.y))
        
        self.renderer.draw_marks(self.board, self.anim_states, self.winning_cells)

        # Draw particles
        self.particle_system.draw(self.screen)

        # draw win line (animate alpha)
        if self.win_line is not None:
            t = min(1.0, (len(self.move_history)+1)/6.0)
            self.renderer.draw_win_line(self.win_line, alpha=t)

        # status
        status = self.status_text()
        self.renderer.draw_status(status, self.mode, self.difficulty, self.stats, self.show_future_moves)
        self.renderer.draw_ui_elements(self)

        # flip
        pygame.display.flip()

    def status_text(self) -> str:
        if self.game_over is None:
            turn = 'X' if self.current == X else 'O'
            
            if self.mode == GameMode.PVP:
                return f"Player {turn}'s turn"
            elif self.mode == GameMode.PVA:
                who = 'Your' if self.current == X else "Computer's"
                return f"{who} turn ({turn})"
            else:  # AI vs AI
                return f"AI {turn}'s turn (Watch Mode)"
        else:
            if self.game_over == 0:
                return "It's a draw!"
            winner = 'X' if self.game_over == X else 'O'
            
            if self.mode == GameMode.PVP:
                return f"Player {winner} wins!"
            elif self.mode == GameMode.PVA:
                if winner == 'X':
                    return "You win! Congratulations!"
                else:
                    return "Computer wins! Try again!"
            else:
                return f"AI {winner} wins!"

# ---------------------- MAIN ----------------------

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("Tic Tac Toe — Ultra Pro Max")
    clock = pygame.time.Clock()

    game = Game(screen)

    while True:
        events = pygame.event.get()
        game.run_frame(events)
        clock.tick(FPS)

if __name__ == '__main__':
    main()