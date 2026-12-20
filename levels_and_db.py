"""
Module quản lý cấu hình chế độ Tự do, 5 màn Thử thách và cơ sở dữ liệu SQLite (Chủ đề 5.3).
Lưu trữ lịch sử điểm để truy vấn 3 lượt chơi gần nhất và điểm cao nhất.
"""

import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "game_data.db")


def _build_maze_2cell(width: int, height: int, wall_rects: List[Tuple[int, int, int, int]]) -> List[Tuple[int, int]]:
    """Tạo danh sách tọa độ tường từ các khối hình chữ nhật (x1, y1, x2, y2)."""
    walls = set()
    for x1, y1, x2, y2 in wall_rects:
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                if 0 <= x < width and 0 <= y < height:
                    walls.add((x, y))
    return sorted(walls)


def _build_level_1_obstacles() -> List[Tuple[int, int]]:
    """
    Màn 1 (20x16): Vật cản dày đặc hơn, bố trí bất đối xứng thông minh
    tạo nhiều vòng luân hồi, không có ngõ cụt.
    """
    wall_rects = [
        (2, 2, 5, 3),
        (8, 2, 11, 2),
        (14, 2, 17, 3),
        (2, 6, 3, 9),
        (6, 5, 8, 7),
        (11, 5, 13, 6),
        (16, 6, 17, 9),
        (6, 10, 7, 13),
        (10, 9, 13, 10),
        (2, 12, 4, 13),
        (10, 13, 13, 13),
        (15, 12, 17, 13),
    ]
    return _build_maze_2cell(20, 16, wall_rects)


def _build_micromouse_obstacles() -> List[Tuple[int, int]]:
    """
    Màn 2 (30x22): Mê cung lấy cảm hứng từ cuộc thi Micromouse ngoài đời,
    kích thước lớn, nhiều nhánh rẽ và vòng lặp phức tạp dẫn vào tâm (14, 11),
    hành lang rộng tối thiểu 2 ô.
    """
    wall_rects = [
        # Khung phân tầng ngoài
        (3, 2, 3, 18),
        (3, 2, 26, 2),
        (26, 2, 26, 19),
        (6, 19, 26, 19),
        # Các nhánh rẽ từ vòng ngoài
        (6, 2, 6, 8),
        (6, 11, 6, 16),
        (9, 5, 16, 5),
        (19, 5, 23, 5),
        (23, 5, 23, 13),
        (18, 16, 26, 16),
        # Tầng giữa bao quanh khu vực trung tâm
        (9, 8, 9, 16),
        (9, 16, 15, 16),
        (19, 8, 19, 13),
        (12, 8, 19, 8),
        # Phòng trung tâm (đích ở (14, 11), có cửa vào từ bên phải/dưới)
        (12, 10, 12, 13),
        (12, 13, 16, 13),
        (16, 10, 16, 11),
    ]
    return _build_maze_2cell(30, 22, wall_rects)


def _build_level_3_obstacles() -> List[Tuple[int, int]]:
    """Màn 3 (20x16): Mê cung bóng tối nhỏ, hành lang rộng tối thiểu 2 ô."""
    wall_rects = [
        (3, 0, 3, 5),
        (3, 8, 3, 13),
        (6, 3, 13, 3),
        (7, 6, 7, 12),
        (7, 12, 14, 12),
        (11, 6, 11, 9),
        (16, 2, 16, 7),
        (16, 10, 16, 13),
        (14, 7, 15, 7),
    ]
    return _build_maze_2cell(20, 16, wall_rects)


def _build_level_4_obstacles() -> List[Tuple[int, int]]:
    """Màn 4 (30x22): Mê cung bóng tối lớn (diện tích ~2 lần Màn 3)."""
    wall_rects = [
        (4, 0, 4, 7),
        (4, 10, 4, 18),
        (7, 4, 16, 4),
        (9, 7, 9, 15),
        (9, 15, 18, 15),
        (4, 18, 12, 18),
        (15, 18, 24, 18),
        (14, 7, 14, 12),
        (19, 2, 19, 11),
        (19, 14, 19, 15),
        (22, 8, 26, 8),
        (24, 0, 24, 5),
        (24, 11, 24, 18),
        (27, 14, 29, 14),
    ]
    return _build_maze_2cell(30, 22, wall_rects)


def _build_level_5_obstacles() -> List[Tuple[int, int]]:
    """Màn 5 (20x16): Phong cách cổ điển Nokia có tường chia phòng và khe hở xuyên biên."""
    wall_rects = [
        (0, 0, 6, 0),
        (13, 0, 19, 0),
        (0, 15, 6, 15),
        (13, 15, 19, 15),
        (0, 1, 0, 5),
        (0, 10, 0, 14),
        (19, 1, 19, 5),
        (19, 10, 19, 14),
        (9, 1, 9, 6),
        (3, 5, 6, 5),
        (13, 5, 16, 5),
        (3, 10, 8, 10),
        (11, 10, 16, 10),
        (11, 11, 11, 13),
    ]
    return _build_maze_2cell(20, 16, wall_rects)


FREE_MODE_CONFIG: dict = {
    "name": "Chế độ Tự do",
    "guide": "Ăn táo xuất hiện ngẫu nhiên để ghi điểm.\nKhông có vật cản, nhưng đâm vào biên sẽ thua.",
    "width": 20,
    "height": 16,
    "speed_ms": 165,
    "wrap_around": False,
    "fog_radius": None,
    "has_food": True,
    "fixed_length": None,
    "target_score": None,
    "bonus_score": 0,
    "time_based_score": False,
    "fill_board_win": False,
    "start_snake": [(10, 8), (10, 9), (10, 10)],
    "start_dir": 0,
    "goal": None,
    "obstacles": [],
}


LEVELS: Dict[int, dict] = {
    1: {
        "name": "Màn 1: Vòng luân hồi",
        "guide": "Né các khối tường dày đặc, đi vòng\nluân hồi ăn táo. Đạt 80 điểm để qua màn.",
        "width": 20,
        "height": 16,
        "speed_ms": 180,
        "wrap_around": False,
        "fog_radius": None,
        "has_food": True,
        "fixed_length": None,
        "target_score": 80,
        "bonus_score": 0,
        "time_based_score": False,
        "fill_board_win": False,
        "start_snake": [(9, 8), (9, 9), (9, 10)],
        "start_dir": 0,
        "goal": None,
        "obstacles": _build_level_1_obstacles(),
    },
    2: {
        "name": "Màn 2: Micromouse",
        "guide": "Tìm đường vào tâm mê cung (ô vàng).\nVề đích càng nhanh, điểm càng cao!",
        "width": 30,
        "height": 22,
        "speed_ms": 145,
        "wrap_around": False,
        "fog_radius": None,
        "has_food": False,
        "fixed_length": 5,
        "target_score": None,
        "bonus_score": 600,
        "time_based_score": True,
        "fill_board_win": False,
        "start_snake": [(1, 17), (1, 18), (1, 19), (1, 20), (1, 21)],
        "start_dir": 0,
        "goal": (14, 11),
        "obstacles": _build_micromouse_obstacles(),
    },
    3: {
        "name": "Màn 3: Mê cung bóng tối",
        "guide": "Bóng tối che phủ toàn bộ mê cung.\nChỉ sáng bán kính 3 ô quanh đầu rắn & đích.",
        "width": 20,
        "height": 16,
        "speed_ms": 160,
        "wrap_around": False,
        "fog_radius": 3,
        "has_food": False,
        "fixed_length": 6,
        "target_score": None,
        "bonus_score": 150,
        "time_based_score": False,
        "fill_board_win": False,
        "start_snake": [(1, 6), (1, 7), (1, 8), (1, 9), (1, 10), (1, 11)],
        "start_dir": 0,
        "goal": (18, 1),
        "obstacles": _build_level_3_obstacles(),
    },
    4: {
        "name": "Màn 4: Mê cung bóng tối (mở rộng)",
        "guide": "Mê cung bóng tối kích thước lớn gấp đôi.\nTìm đường đến ô vàng phát sáng để thắng.",
        "width": 30,
        "height": 22,
        "speed_ms": 145,
        "wrap_around": False,
        "fog_radius": 3,
        "has_food": False,
        "fixed_length": 8,
        "target_score": None,
        "bonus_score": 250,
        "time_based_score": False,
        "fill_board_win": False,
        "start_snake": [(1, 8), (1, 9), (1, 10), (1, 11), (1, 12), (1, 13), (1, 14), (1, 15)],
        "start_dir": 0,
        "goal": (28, 19),
        "obstacles": _build_level_4_obstacles(),
    },
    5: {
        "name": "Màn 5: Cổ điển xuyên biên",
        "guide": "Có thể đi xuyên qua khe hở ở biên sang\nphía đối diện! Ăn táo phủ kín bản đồ để thắng.",
        "width": 20,
        "height": 16,
        "speed_ms": 150,
        "wrap_around": True,
        "fog_radius": None,
        "has_food": True,
        "fixed_length": None,
        "target_score": None,
        "bonus_score": 300,
        "time_based_score": False,
        "fill_board_win": True,
        "start_snake": [(6, 8), (5, 8), (4, 8)],
        "start_dir": 2,
        "goal": None,
        "obstacles": _build_level_5_obstacles(),
    },
}


def get_level_config(level: int) -> dict:
    """Trả về cấu hình của màn chơi tương ứng (level=0 là Chế độ Tự do)."""
    if level == 0:
        return FREE_MODE_CONFIG
    if level in LEVELS:
        return LEVELS[level]
    return LEVELS[max(LEVELS.keys())]


def init_db(db_path: str = DB_PATH) -> None:
    """Khởi tạo file SQLite và bảng lưu điểm nếu chưa tồn tại."""
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                score INTEGER NOT NULL,
                level INTEGER NOT NULL,
                played_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_score(score: int, level: int, db_path: str = DB_PATH) -> None:
    """Lưu kết quả một lượt chơi vào cơ sở dữ liệu SQLite."""
    init_db(db_path)
    played_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO scores (score, level, played_at) VALUES (?, ?, ?)",
            (int(score), int(level), played_at),
        )
        conn.commit()
    finally:
        conn.close()


def get_recent_scores(
    limit: int = 3, level: Optional[int] = None, db_path: str = DB_PATH
) -> List[Tuple[int, int, str]]:
    """Lấy danh sách `limit` lượt chơi gần nhất (lọc theo `level` nếu có)."""
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        if level is not None:
            cursor.execute(
                "SELECT score, level, played_at FROM scores WHERE level = ? ORDER BY id DESC LIMIT ?",
                (int(level), int(limit)),
            )
        else:
            cursor.execute(
                "SELECT score, level, played_at FROM scores ORDER BY id DESC LIMIT ?",
                (int(limit),),
            )
        return cursor.fetchall()
    finally:
        conn.close()


def get_high_score(level: Optional[int] = None, db_path: str = DB_PATH) -> int:
    """Lấy điểm cao nhất đã lưu trong SQLite (lọc theo `level` nếu có)."""
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        if level is not None:
            cursor.execute("SELECT MAX(score) FROM scores WHERE level = ?", (int(level),))
        else:
            cursor.execute("SELECT MAX(score) FROM scores")
        row = cursor.fetchone()
        return int(row[0]) if row and row[0] is not None else 0
    finally:
        conn.close()
