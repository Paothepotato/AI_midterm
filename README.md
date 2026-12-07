# Báo Cáo Cuối Kỳ Trí Tuệ Nhân Tạo (AI Final Project)

Tổng hợp 3 bài toán Trí tuệ nhân tạo sử dụng Python, bao gồm giải bài toán thỏa mãn ràng buộc (CSP/SAT) và tìm kiếm đối kháng (Adversarial Search):
- **Task 1 — N-Queens**: Giải bài toán N-Queens bằng SAT (Glucose3) và tìm kiếm cục bộ Minimum-Conflicts (`random` & `max_conflict`).
- **Task 2 — Tank Battle AI (Battle City NES Style)**: Tìm kiếm đối kháng với Minimax, Alpha-Beta Pruning và Heuristic.
- **Task 3 — Kakuro**: Giải câu đố Kakuro bằng lan truyền ràng buộc (Constraint Propagation), lọc miền giá trị, quay lui (Backtracking) và trực quan hóa bằng Pygame.

---

## 1. Yêu cầu hệ thống & Cài đặt

### Yêu cầu
- **Python**: 3.8 trở lên (khuyến nghị Python 3.10+)
- **Thư viện**: `pygame`, `numpy`, `scipy`, `matplotlib`, `python-sat` (đã liệt kê trong `requirements.txt`)

### Cài đặt môi trường và thư viện

1. *(Khuyến nghị)* Tạo và kích hoạt môi trường ảo:

```bash
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate
```

2. Cài đặt toàn bộ thư viện từ `requirements.txt`:

```bash
pip install -r requirements.txt
```

> **Ghi chú môi trường benchmark:** Các file kết quả benchmark có sẵn trong repo được ghi nhận trên Windows 10 (`10.0.19045-SP0`), Python 3.14.7, CPU Intel64 Family 6 Model 140. Thời gian chạy thực tế phụ thuộc vào phần cứng và môi trường chạy.

---

## 2. Cấu trúc thư mục dự án

```text
BaoCaoCKAI/
├── README.md
├── requirements.txt
├── task1/                         # Task 1: N-Queens (SAT & Min-Conflicts)
│   ├── nqueens.py                 # Bộ giải SAT (Glucose3) và Min-Conflicts
│   ├── run.py                     # Giao diện dòng lệnh (CLI)
│   ├── experiments.py             # Chạy benchmark và xuất CSV
│   ├── test_solvers.py            # Unit tests cho Task 1
│   └── results/                   # Kết quả benchmark (.csv) và thông tin môi trường
├── task2/                         # Task 2: Tank Battle AI (Adversarial Search)
│   ├── main.py                    # Chạy game đối kháng AI với giao diện Pygame
│   ├── benchmark.py               # Chạy benchmark so sánh thuật toán (headless)
│   ├── agents/                    # Minimax, Alpha-Beta, Heuristic, Loader
│   ├── core/                      # Game engine, trạng thái, thực thể, luật chơi
│   ├── maps/                      # Bản đồ (default_13x13.txt, obstacle_13x13.txt, endgame_5x5.txt)
│   ├── ui/                        # Pygame renderer và sprites
│   ├── tests/                     # Unit tests cho Task 2
│   └── benchmark_results.csv      # Kết quả benchmark đã ghi nhận
└── task3/                         # Task 3: Kakuro (CSP & Pygame Visualizer)
    ├── kakuro.py                  # Mô hình bài toán và bộ giải ràng buộc
    ├── run.py                     # Giao diện dòng lệnh (CLI)
    ├── experiments.py             # Chạy benchmark Kakuro
    ├── ui.py                      # Trình trực quan hóa Pygame
    ├── test_solvers.py            # Unit tests cho Task 3
    ├── data/                      # Dữ liệu bảng Kakuro (.json) và ảnh tham chiếu
    └── results/                   # Lời giải (.json), ảnh preview và benchmark (.csv)
```

---

## 3. Hướng dẫn chạy từng Task

### Task 1 — N-Queens

Giải bài toán N-Queens với 3 phương pháp:
- `sat`: Mã hóa SAT và giải bằng Glucose3
- `random`: Tìm kiếm Minimum-Conflicts chọn ngẫu nhiên
- `max_conflict`: Tìm kiếm Minimum-Conflicts ưu tiên quân hậu xung đột nhiều nhất

```bash
# Giải N-Queens (N=8) bằng từng phương pháp
python task1/run.py queens 8 --method sat
python task1/run.py queens 8 --method random --seed 0
python task1/run.py queens 8 --method max_conflict --seed 0
```

Chạy benchmark và xuất kết quả CSV vào `task1/results/`:

```bash
python task1/run.py benchmark --ns 4 8 16 32 --trials 10 --max-steps 3000
```

#### Tóm tắt kết quả benchmark N-Queens (`task1/results/nqueens_summary.csv`)
Thực hiện 10 lần thử (trials) cho mỗi kích thước và chiến lược (số bước và thời gian trung bình tính trên tất cả các lần thử):

| N | Strategy | Success rate | Mean steps | Mean time (s) |
|---:|---|---:|---:|---:|
| 4 | Random | 100% | 7.8 | 0.000143 |
| 4 | Max-conflict | 100% | 7.7 | 0.000102 |
| 8 | Random | 90% | 153.6 | 0.004909 |
| 8 | Max-conflict | 70% | 332.5 | 0.010705 |
| 16 | Random | 100% | 107.7 | 0.011418 |
| 16 | Max-conflict | 90% | 144.0 | 0.015170 |
| 32 | Random | 100% | 89.8 | 0.034625 |
| 32 | Max-conflict | 100% | 73.5 | 0.028414 |

---

### Task 2 — Tank Battle AI (Battle City NES Style)

Hỗ trợ 4 thuật toán AI tích hợp sẵn: `minimax`, `alphabeta`, `heuristic_minimax`, `heuristic_alphabeta`. Xem toàn bộ tùy chọn bằng `python task2/main.py --help`.

```bash
# Chạy mặc định trên bản đồ 13x13
python task2/main.py

# Chọn thuật toán đối kháng cho P1 và P2
python task2/main.py --p1 heuristic_alphabeta --p2 heuristic_minimax --depth 3

# Chọn bản đồ khác (endgame 5x5 hoặc bản đồ có vật cản 13x13)
python task2/main.py --map task2/maps/endgame_5x5.txt --p1 minimax --p2 alphabeta --depth 3
python task2/main.py --map task2/maps/obstacle_13x13.txt --p1 heuristic_alphabeta --p2 alphabeta

# Tùy chỉnh HP, số chu kỳ tối đa và mở ở chế độ tạm dừng
python task2/main.py --tank-hp 3 --base-hp 2 --max-cycles 100 --paused
```

Nạp agent từ file Python bên ngoài (nếu có):

```bash
python task2/main.py --p1-file path/to/agent1.py --p1-class MyAgent1 --p2-file path/to/agent2.py
```

**Phím điều khiển trong giao diện Tank Battle (Task 2):**

| Phím / Thao tác | Chức năng |
|---|---|
| `Space` | Chạy / Tạm dừng (Play / Pause) |
| `Left / Right Arrow` | Tua lùi / Tiến từng bước trong lịch sử trận đấu |
| `R` | Đặt lại trận đấu (Reset) |
| `1` / `2` / `3` | Chọn tốc độ mô phỏng |
| Sidebar controls | Thay đổi thuật toán AI trực tiếp trên giao diện |

Chạy benchmark so sánh hiệu năng các thuật toán (chạy từ thư mục `task2/` hoặc từ thư mục gốc):

```bash
cd task2
python benchmark.py --depths 2 3 4 --output benchmark_results.csv
cd ..
```

#### Tóm tắt kết quả benchmark Tank Battle (`task2/benchmark_results.csv`)
So sánh các thuật toán đối đầu với `Heuristic Alpha-Beta` trên bản đồ `endgame 5x5` và `full-game 13x13` (mỗi dòng là 1 trận đấu; `0.50` biểu thị kết quả hòa; Minimax ở depth 4 được bỏ qua mặc định do thời gian chạy lâu):

| Scenario | Algorithm | Depth | Avg. time (ms) | Nodes explored | Recorded win rate |
|---|---|---:|---:|---:|---:|
| Endgame (5x5) | Minimax | 3 | 152.457 | 268,170 | 0.50 |
| Endgame (5x5) | Alpha-Beta | 3 | 2.448 | 3,390 | 0.50 |
| Endgame (5x5) | Heuristic Alpha-Beta | 3 | 3.344 | 3,390 | 0.50 |
| Full-Game (13x13) | Heuristic Minimax | 3 | 419.988 | 2,688,924 | 0.50 |
| Full-Game (13x13) | Heuristic Alpha-Beta | 3 | 9.540 | 54,118 | 0.50 |

---

### Task 3 — Kakuro

Giải bảng Kakuro qua dòng lệnh (hỗ trợ `small` và `large`):

```bash
python task3/run.py kakuro --board small
python task3/run.py kakuro --board large
```

Mở trình trực quan hóa tương tác bằng Pygame:

```bash
python task3/run.py ui --board small
python task3/run.py ui --board large
python task3/run.py ui --board backtrack_demo
```

**Phím điều khiển trong giao diện Kakuro (Task 3):**

| Phím | Chức năng |
|---|---|
| `Right Arrow` | Bước tìm kiếm tiếp theo |
| `Space` | Chạy / Tạm dừng (Play / Pause) |
| `R` | Đặt lại bảng (Reset) |
| `Tab` | Chuyển đổi bảng câu đố |
| `+` / `-` | Tăng / Giảm tốc độ |
| `Escape` | Đóng trình trực quan hóa |

Chạy benchmark Kakuro (xuất kết quả vào `task3/results/`):

```bash
python task3/run.py benchmark --trials 10
```

#### Tóm tắt kết quả benchmark Kakuro (`task3/results/kakuro.csv`)
Thực hiện 10 lần thử cho mỗi bảng và chế độ heuristic (lưu ý cache được làm ấm sau lần chạy đầu tiên):

| Board | Heuristics | Success | Nodes | Mean time (s) |
|---|---|---:|---:|---:|
| Small | Off | 10/10 | 1 | 0.00208 |
| Small | On | 10/10 | 1 | 0.00216 |
| Large | Off | 10/10 | 384 | 0.51296 |
| Large | On | 10/10 | 384 | 0.51813 |

---

## 4. Chạy kiểm thử (Unit Tests)

Chạy kiểm thử cho từng task để xác nhận mọi thành phần hoạt động đúng:

```bash
# Task 1 (từ thư mục gốc)
python task1/test_solvers.py

# Task 2 (chạy từ thư mục task2 để resolve đúng package imports)
cd task2
python -m unittest discover -s tests -v
cd ..

# Task 3 (từ thư mục gốc)
python task3/test_solvers.py
```
