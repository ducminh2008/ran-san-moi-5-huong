import random
import time
from typing import Optional, Set, Tuple

from levels_and_db import DB_PATH, LEVELS, get_level_config, save_score

DIRECTIONS = [
    (0, -1),
    (1, -1),
    (1, 0),
    (1, 1),
    (0, 1),
    (-1, 1),
    (-1, 0),
    (-1, -1),
]

VALID_RELATIVE_OFFSETS = {-2, -1, 0, 1, 2}


class SnakeGame:

    def __init__(self, start_level: int = 1, db_path: str = DB_PATH) -> None:
        self.db_path = db_path
        self.level: int = start_level
        self.level_name: str = ""
        self.guide: str = ""
        self.grid_width: int = 20
        self.grid_height: int = 16
        self.speed_ms: int = 180
        self.wrap_around: bool = False
        self.fog_radius: Optional[int] = None
        self.has_food: bool = True
        self.fixed_length: Optional[int] = None
        self.target_score: Optional[int] = None
        self.bonus_score: int = 0
        self.time_based_score: bool = False
        self.fill_board_win: bool = False
        self.goal: Optional[Tuple[int, int]] = None
        self.obstacles: Set[Tuple[int, int]] = set()
        self.start_time: float = time.time()

        self.score: int = 0
        self.snake = []
        self.dir_idx: int = 0
        self.pending_dir_idx: Optional[int] = None
        self.food: Optional[Tuple[int, int]] = None

        self.game_over: bool = False
        self.level_cleared: bool = False
        self.game_won: bool = False
        self.score_saved: bool = False

        self.reset(level=start_level)

    def reset(self, level: int = 1) -> None:
        cfg = get_level_config(level)
        self.level = level
        self.level_name = cfg["name"]
        self.guide = cfg["guide"]
        self.grid_width = cfg["width"]
        self.grid_height = cfg["height"]
        self.speed_ms = cfg["speed_ms"]
        self.wrap_around = cfg["wrap_around"]
        self.fog_radius = cfg["fog_radius"]
        self.has_food = cfg["has_food"]
        self.fixed_length = cfg["fixed_length"]
        self.target_score = cfg["target_score"]
        self.bonus_score = cfg["bonus_score"]
        self.time_based_score = cfg.get("time_based_score", False)
        self.fill_board_win = cfg["fill_board_win"]
        self.goal = cfg["goal"]
        self.obstacles = set(cfg["obstacles"])
        self.start_time = time.time()

        self.score = 0
        self.snake = list(cfg["start_snake"])
        self.dir_idx = cfg["start_dir"]
        self.pending_dir_idx = None

        self.game_over = False
        self.level_cleared = False
        self.game_won = False
        self.score_saved = False

        self.food = self._spawn_food() if self.has_food else None

    def set_absolute_direction(self, new_dir_idx: int) -> bool:
        if not (0 <= new_dir_idx < 8):
            return False
        diff = (new_dir_idx - self.dir_idx) % 8
        signed_diff = diff if diff <= 4 else diff - 8
        if signed_diff not in VALID_RELATIVE_OFFSETS:
            return False
        self.pending_dir_idx = new_dir_idx
        return True

    def is_cell_visible(self, x: int, y: int) -> bool:
        if self.fog_radius is None:
            return True
        if self.goal is not None and (x, y) == self.goal:
            return True
        hx, hy = self.snake[0]
        return max(abs(x - hx), abs(y - hy)) <= self.fog_radius

    def _spawn_food(self) -> Optional[Tuple[int, int]]:
        occupied = set(self.snake) | self.obstacles
        free_cells = [
            (x, y)
            for x in range(self.grid_width)
            for y in range(self.grid_height)
            if (x, y) not in occupied
        ]
        if not free_cells:
            return None
        return random.choice(free_cells)

    def _save_once(self) -> None:
        if not self.score_saved:
            save_score(self.score, self.level, db_path=self.db_path)
            self.score_saved = True

    def _is_collision(self, nx: int, ny: int, dx: int, dy: int, will_eat: bool) -> bool:
        if not self.wrap_around:
            if nx < 0 or nx >= self.grid_width or ny < 0 or ny >= self.grid_height:
                return True

        if (nx, ny) in self.obstacles:
            return True

        hx, hy = self.snake[0]
        if dx != 0 and dy != 0:
            adj1_x = (hx + dx) % self.grid_width if self.wrap_around else hx + dx
            adj1_y = hy
            adj2_x = hx
            adj2_y = (hy + dy) % self.grid_height if self.wrap_around else hy + dy
            if (adj1_x, adj1_y) in self.obstacles and (adj2_x, adj2_y) in self.obstacles:
                return True

        body_to_check = self.snake if will_eat else self.snake[:-1]
        if (nx, ny) in body_to_check:
            return True

        return False

    def step(self) -> str:
        if self.game_over:
            return "game_over"
        if self.game_won:
            return "game_won"
        if self.level_cleared:
            return "level_cleared"

        if self.pending_dir_idx is not None:
            self.dir_idx = self.pending_dir_idx
            self.pending_dir_idx = None

        dx, dy = DIRECTIONS[self.dir_idx]
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy

        if self.wrap_around:
            nx %= self.grid_width
            ny %= self.grid_height

        will_eat = self.has_food and self.food is not None and (nx, ny) == self.food

        if self._is_collision(nx, ny, dx, dy, will_eat):
            self.game_over = True
            self._save_once()
            return "game_over"

        self.snake.insert(0, (nx, ny))

        if self.goal is not None and (nx, ny) == self.goal:
            if not will_eat:
                self.snake.pop()
            if self.time_based_score:
                elapsed = int(time.time() - self.start_time)
                self.score += max(50, self.bonus_score - elapsed * 10)
            else:
                self.score += self.bonus_score
            self.level_cleared = True
            self._save_once()
            return "level_cleared"

        if will_eat:
            self.score += 10
            if self.target_score is not None and self.score >= self.target_score:
                self.level_cleared = True
                self._save_once()
                return "level_cleared"

            next_food = self._spawn_food()
            if next_food is None and self.fill_board_win:
                self.food = None
                self.score += self.bonus_score
                self.game_won = True
                self._save_once()
                return "game_won"

            self.food = next_food
            return "ate"

        self.snake.pop()
        return "moved"
