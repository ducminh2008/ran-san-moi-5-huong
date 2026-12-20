import tkinter as tk
from tkinter import ttk
from typing import Optional, Set

from game_logic import DIRECTIONS, SnakeGame
from levels_and_db import LEVELS, get_high_score, get_recent_scores, init_db


class SnakeGUI:

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Rắn Săn Mồi 5 Hướng - Dự án lớn CNTT")
        self.root.configure(bg="#121826")
        self.root.resizable(False, False)

        init_db()
        self.game = SnakeGame(start_level=1)
        self.is_paused: bool = False
        self.after_id: Optional[str] = None
        self.pressed_keys: Set[str] = set()
        self.cell_size: int = 26

        self.menu_frame = tk.Frame(self.root, bg="#121826", padx=48, pady=36)
        self.challenge_frame = tk.Frame(self.root, bg="#121826", padx=48, pady=36)
        self.game_frame = tk.Frame(self.root, bg="#121826", padx=18, pady=18)

        self._build_menu_ui()
        self._build_challenge_ui()
        self._build_game_ui()
        self._bind_events()

        self.show_menu()

    def _build_menu_ui(self) -> None:
        tk.Label(
            self.menu_frame,
            text="RẮN SĂN MỒI 5 HƯỚNG",
            font=("Segoe UI", 28, "bold"),
            fg="#38bdf8",
            bg="#121826",
        ).pack(pady=(0, 8))

        tk.Label(
            self.menu_frame,
            text="Chọn chế độ chơi",
            font=("Segoe UI", 13),
            fg="#cbd5e1",
            bg="#121826",
        ).pack(pady=(0, 20))

        mode_box = tk.Frame(self.menu_frame, bg="#1e293b", padx=28, pady=22)
        mode_box.pack(fill=tk.X, pady=(0, 20))

        tk.Button(
            mode_box,
            text="CHẾ ĐỘ TỰ DO",
            font=("Segoe UI", 13, "bold"),
            bg="#16a34a",
            fg="#ffffff",
            activebackground="#15803d",
            activeforeground="#ffffff",
            width=30,
            pady=10,
            bd=0,
            cursor="hand2",
            command=lambda: self.start_level(0),
        ).pack(pady=(0, 12))

        tk.Button(
            mode_box,
            text="THỬ THÁCH (5 MÀN)",
            font=("Segoe UI", 13, "bold"),
            bg="#0284c7",
            fg="#ffffff",
            activebackground="#0369a1",
            activeforeground="#ffffff",
            width=30,
            pady=10,
            bd=0,
            cursor="hand2",
            command=self.show_challenges,
        ).pack()

        guide = (
            "Điều khiển cố định 8 hướng (lọc 5 hướng phía trước đầu rắn):\n"
            "  W / ↑ : Lên             |  S / ↓ : Xuống\n"
            "  A / ← : Trái            |  D / → : Phải\n"
            "  W+A   : Chéo lên-trái   |  W+D   : Chéo lên-phải\n"
            "  S+A   : Chéo xuống-trái |  S+D   : Chéo xuống-phải\n"
            "  Space : Tạm dừng / Tiếp tục"
        )
        tk.Label(
            self.menu_frame,
            text=guide,
            font=("Consolas", 10),
            fg="#cbd5e1",
            bg="#0f172a",
            justify=tk.LEFT,
            padx=16,
            pady=12,
        ).pack(fill=tk.X)

    def _build_challenge_ui(self) -> None:
        tk.Label(
            self.challenge_frame,
            text="CHỌN MÀN THỬ THÁCH",
            font=("Segoe UI", 24, "bold"),
            fg="#38bdf8",
            bg="#121826",
        ).pack(pady=(0, 16))

        levels_box = tk.Frame(self.challenge_frame, bg="#1e293b", padx=24, pady=20)
        levels_box.pack(fill=tk.X, pady=(0, 18))

        for lvl in sorted(LEVELS.keys()):
            cfg = LEVELS[lvl]
            tk.Button(
                levels_box,
                text=cfg["name"],
                font=("Segoe UI", 12, "bold"),
                bg="#334155",
                fg="#f8fafc",
                activebackground="#475569",
                activeforeground="#ffffff",
                width=34,
                pady=8,
                bd=0,
                cursor="hand2",
                command=lambda l=lvl: self.start_level(l),
            ).pack(pady=5)

        tk.Button(
            self.challenge_frame,
            text="← Quay lại Màn hình chính",
            font=("Segoe UI", 11, "bold"),
            bg="#475569",
            fg="#ffffff",
            activebackground="#64748b",
            activeforeground="#ffffff",
            width=26,
            pady=8,
            bd=0,
            cursor="hand2",
            command=self.show_menu,
        ).pack()

    def _build_game_ui(self) -> None:
        self.canvas_frame = tk.Frame(self.game_frame, bg="#1e293b", bd=2, relief=tk.SOLID)
        self.canvas_frame.pack(side=tk.LEFT, padx=(0, 16))

        self.canvas = tk.Canvas(
            self.canvas_frame,
            width=520,
            height=416,
            bg="#0f172a",
            highlightthickness=0,
        )
        self.canvas.pack()

        side_panel = tk.Frame(self.game_frame, bg="#1e293b", width=275, padx=14, pady=14)
        side_panel.pack(side=tk.RIGHT, fill=tk.Y)
        side_panel.pack_propagate(False)

        self.lbl_level = tk.Label(
            side_panel, text="Màn 1", font=("Segoe UI", 11, "bold"), fg="#38bdf8", bg="#1e293b"
        )
        self.lbl_level.pack(anchor="w", pady=(0, 4))

        self.lbl_score = tk.Label(
            side_panel, text="Điểm: 0", font=("Segoe UI", 12, "bold"), fg="#4ade80", bg="#1e293b"
        )
        self.lbl_score.pack(anchor="w", pady=2)

        self.lbl_goal_info = tk.Label(
            side_panel, text="Mục tiêu: 80", font=("Segoe UI", 9), fg="#cbd5e1", bg="#1e293b"
        )
        self.lbl_goal_info.pack(anchor="w", pady=(0, 8))

        tk.Label(
            side_panel, text="Hướng dẫn màn chơi:", font=("Segoe UI", 9, "bold"), fg="#38bdf8", bg="#1e293b"
        ).pack(anchor="w")
        self.lbl_level_guide = tk.Label(
            side_panel,
            text="",
            font=("Segoe UI", 9),
            fg="#e2e8f0",
            bg="#0f172a",
            justify=tk.LEFT,
            anchor="nw",
            wraplength=235,
            padx=8,
            pady=6,
        )
        self.lbl_level_guide.pack(fill=tk.X, pady=(4, 10))

        self.lbl_high_score = tk.Label(
            side_panel, text="Điểm cao nhất: 0", font=("Segoe UI", 10, "bold"), fg="#facc15", bg="#1e293b"
        )
        self.lbl_high_score.pack(anchor="w", pady=(2, 4))

        tk.Label(
            side_panel, text="3 lượt chơi gần nhất:", font=("Segoe UI", 9, "bold"), fg="#e2e8f0", bg="#1e293b"
        ).pack(anchor="w")

        self.lbl_recent = tk.Label(
            side_panel,
            text="Chưa có dữ liệu",
            font=("Consolas", 9),
            fg="#94a3b8",
            bg="#0f172a",
            justify=tk.LEFT,
            anchor="nw",
            height=4,
            padx=6,
            pady=6,
        )
        self.lbl_recent.pack(fill=tk.X, pady=(4, 10))

        self.btn_pause = ttk.Button(side_panel, text="Tạm dừng (Space)", command=self.toggle_pause)
        self.btn_pause.pack(fill=tk.X, pady=3)

        ttk.Button(side_panel, text="Chơi lại màn này", command=lambda: self.start_level(self.game.level)).pack(
            fill=tk.X, pady=3
        )

    def _bind_events(self) -> None:
        self.root.bind("<KeyPress>", self._on_key_press)
        self.root.bind("<KeyRelease>", self._on_key_release)

    @staticmethod
    def _normalize_key(keysym: str) -> Optional[str]:
        k = keysym.lower()
        alias = {"up": "w", "down": "s", "left": "a", "right": "d"}
        k = alias.get(k, k)
        return k if k in {"w", "a", "s", "d"} else None

    def _on_key_press(self, event: tk.Event) -> None:
        key = event.keysym.lower()
        if key == "space" and self.game_frame.winfo_ismapped():
            self.toggle_pause()
            return

        norm = self._normalize_key(key)
        if norm is not None:
            self.pressed_keys.add(norm)
            self._apply_direction_from_keys()

    def _on_key_release(self, event: tk.Event) -> None:
        norm = self._normalize_key(event.keysym)
        if norm is not None and norm in self.pressed_keys:
            self.pressed_keys.discard(norm)
            self._apply_direction_from_keys()

    def _apply_direction_from_keys(self) -> None:
        if self.is_paused or self.game.game_over or self.game.level_cleared or self.game.game_won:
            return
        keys = self.pressed_keys
        dx = (1 if "d" in keys else 0) - (1 if "a" in keys else 0)
        dy = (1 if "s" in keys else 0) - (1 if "w" in keys else 0)
        if dx == 0 and dy == 0:
            return
        if (dx, dy) in DIRECTIONS:
            dir_idx = DIRECTIONS.index((dx, dy))
            self.game.set_absolute_direction(dir_idx)

    def _cancel_loop(self) -> None:
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def show_menu(self) -> None:
        self._cancel_loop()
        self.pressed_keys.clear()
        self.game_frame.pack_forget()
        self.challenge_frame.pack_forget()
        self._refresh_stats()
        self.menu_frame.pack(fill=tk.BOTH, expand=True)

    def show_challenges(self) -> None:
        self._cancel_loop()
        self.menu_frame.pack_forget()
        self.game_frame.pack_forget()
        self.challenge_frame.pack(fill=tk.BOTH, expand=True)

    def start_level(self, level: int) -> None:
        self._cancel_loop()
        self.pressed_keys.clear()
        self.is_paused = False
        self.btn_pause.config(text="Tạm dừng (Space)")

        self.game.reset(level=level)
        self.cell_size = 22 if self.game.grid_width > 24 else 26
        canvas_w = self.game.grid_width * self.cell_size
        canvas_h = self.game.grid_height * self.cell_size
        self.canvas.config(width=canvas_w, height=canvas_h)

        self.menu_frame.pack_forget()
        self.challenge_frame.pack_forget()
        self.game_frame.pack(fill=tk.BOTH, expand=True)

        self._refresh_stats()
        self._draw()
        self._schedule_next_step()

    def toggle_pause(self) -> None:
        if self.game.game_over or self.game.level_cleared or self.game.game_won:
            return
        self.is_paused = not self.is_paused
        self.btn_pause.config(text="Tiếp tục (Space)" if self.is_paused else "Tạm dừng (Space)")
        self._draw()

    def _schedule_next_step(self) -> None:
        self.after_id = self.root.after(self.game.speed_ms, self._game_loop)

    def _game_loop(self) -> None:
        if not self.is_paused and not self.game.game_over and not self.game.level_cleared and not self.game.game_won:
            status = self.game.step()
            self._refresh_stats()
            self._draw()
            if status in ("game_over", "level_cleared", "game_won"):
                self._show_end_overlay(status)
                return
        self._schedule_next_step()

    def _refresh_stats(self) -> None:
        high = get_high_score(level=self.game.level)
        recent = get_recent_scores(limit=3, level=self.game.level)
        if not recent:
            recent_text = "Chưa có lượt chơi nào."
        else:
            recent_text = "\n".join(
                f"{i}. {sc} điểm" for i, (sc, _, _) in enumerate(recent, start=1)
            )

        self.lbl_level.config(text=self.game.level_name)
        self.lbl_score.config(text=f"Điểm hiện tại: {self.game.score}")
        self.lbl_level_guide.config(text=self.game.guide)

        if self.game.target_score is not None:
            self.lbl_goal_info.config(text=f"Mục tiêu: {self.game.target_score} điểm")
        elif self.game.goal is not None:
            self.lbl_goal_info.config(text="Mục tiêu: Tìm đường đến đích")
        elif self.game.fill_board_win:
            self.lbl_goal_info.config(text="Mục tiêu: Phủ kín bản đồ")
        else:
            self.lbl_goal_info.config(text="Mục tiêu: Ghi điểm cao nhất")

        self.lbl_high_score.config(text=f"Điểm cao nhất: {high}")
        self.lbl_recent.config(text=recent_text)

    def _show_end_overlay(self, status: str) -> None:
        canvas_w = self.game.grid_width * self.cell_size
        canvas_h = self.game.grid_height * self.cell_size

        overlay = tk.Frame(self.canvas, bg="#020617", bd=2, relief=tk.SOLID, padx=20, pady=16)

        if status == "level_cleared":
            title_text = "HOÀN THÀNH MÀN!"
            title_color = "#4ade80"
        elif status == "game_won":
            title_text = "CHIẾN THẮNG TOÀN BỘ!"
            title_color = "#facc15"
        else:
            title_text = "GAME OVER"
            title_color = "#ef4444"

        tk.Label(overlay, text=title_text, font=("Segoe UI", 15, "bold"), fg=title_color, bg="#020617").pack(
            pady=(0, 6)
        )
        tk.Label(
            overlay, text=f"Điểm đạt được: {self.game.score}", font=("Segoe UI", 11), fg="#f8fafc", bg="#020617"
        ).pack(pady=(0, 12))

        btn_row = tk.Frame(overlay, bg="#020617")
        btn_row.pack()

        ttk.Button(btn_row, text="Chơi lại", command=lambda: self.start_level(self.game.level)).pack(
            side=tk.LEFT, padx=4
        )
        if status == "level_cleared" and self.game.level > 0 and (self.game.level + 1) in LEVELS:
            ttk.Button(
                btn_row,
                text="Qua màn tiếp theo",
                command=lambda: self.start_level(self.game.level + 1),
            ).pack(side=tk.LEFT, padx=4)

        ttk.Button(btn_row, text="Về màn hình chính", command=self.show_menu).pack(side=tk.LEFT, padx=4)

        self.canvas.create_window(canvas_w // 2, canvas_h // 2, window=overlay)

    def _draw(self) -> None:
        self.canvas.delete("all")
        cs = self.cell_size
        w, h = self.game.grid_width, self.game.grid_height

        for x in range(w):
            for y in range(h):
                x1, y1 = x * cs, y * cs
                x2, y2 = x1 + cs, y1 + cs
                if not self.game.is_cell_visible(x, y):
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill="#020617", outline="#020617")
                    continue

                if (x, y) in self.game.obstacles:
                    self.canvas.create_rectangle(
                        x1 + 1, y1 + 1, x2 - 1, y2 - 1, fill="#64748b", outline="#94a3b8"
                    )
                else:
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill="#0f172a", outline="#1e293b")

        if self.game.goal is not None:
            gx, gy = self.game.goal
            self.canvas.create_oval(
                gx * cs + 2, gy * cs + 2, (gx + 1) * cs - 2, (gy + 1) * cs - 2,
                fill="#facc15", outline="#fef08a", width=2
            )

        if self.game.food is not None:
            fx, fy = self.game.food
            if self.game.is_cell_visible(fx, fy):
                self.canvas.create_oval(
                    fx * cs + 4, fy * cs + 4, (fx + 1) * cs - 4, (fy + 1) * cs - 4,
                    fill="#ef4444", outline="#fca5a5", width=2
                )

        for idx, (sx, sy) in enumerate(self.game.snake):
            if not self.game.is_cell_visible(sx, sy):
                continue
            x1, y1 = sx * cs + 2, sy * cs + 2
            x2, y2 = (sx + 1) * cs - 2, (sy + 1) * cs - 2
            if idx == 0:
                self.canvas.create_rectangle(x1, y1, x2, y2, fill="#22c55e", outline="#bbf7d0", width=2)
                dx, dy = DIRECTIONS[self.game.dir_idx]
                cx = sx * cs + cs // 2 + dx * (cs // 5)
                cy = sy * cs + cs // 2 + dy * (cs // 5)
                self.canvas.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill="#0f172a", outline="")
            else:
                self.canvas.create_rectangle(x1, y1, x2, y2, fill="#16a34a", outline="#15803d")

        if self.is_paused:
            self.canvas.create_text(
                (w * cs) // 2,
                (h * cs) // 2,
                text="TẠM DỪNG",
                font=("Segoe UI", 22, "bold"),
                fill="#facc15",
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = SnakeGUI(root)
    root.mainloop()
