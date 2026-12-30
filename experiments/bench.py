"""效能實驗：ODXT、CKSE、CKSE-DL 的新增、搜尋、刪除時間，以及同步的額外成本。

執行（在專案根目錄）：
    python experiments/bench.py

輸出：
    - 終端機印出報告表 4.2 的各項數字（每項 3 次平均，單位 ms）
    - experiments/results/bench.txt   同樣的內容
    - docs/figures/bench_add.png、bench_search.png（有安裝 matplotlib 才會畫）

時間只計算客戶端與雲端在同一台電腦上的運算，不含網路傳輸；不同電腦的絕對數字會不同，
但三種方法之間的相對關係應該一致。
"""

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from compare import Mine, Plain, load  # noqa: E402

REPEAT = 3
SCHEMES = [
    ("ODXT", lambda: Plain(load("ODXT"))),
    ("CKSE", lambda: Plain(load("CKSE"))),
    ("CKSE-DL", lambda: Mine(load("CKSE_DL", ["dellog"]))),
]
lines = []


def out(s=""):
    print(s)
    lines.append(s)


def ms(f):
    t = time.perf_counter()
    f()
    return (time.perf_counter() - t) * 1000


def add_time(make, n):
    total = 0.0
    for _ in range(REPEAT):
        x = make()
        total += ms(lambda: [x.add("w", i) for i in range(n)])
    return total / REPEAT


def search_time(make, n1, n2):
    x = make()
    for i in range(n1):
        x.add("w1", i)
    for i in range(n2):
        x.add("w2", i)
    return sum(ms(lambda: x.search(["w1", "w2"])) for _ in range(REPEAT)) / REPEAT


def delete_time(make, n=1000, k=500):
    dt = st = 0.0
    for _ in range(REPEAT):
        x = make()
        for i in range(n):
            x.add("w1", i)
            x.add("w2", i)
        dt += ms(lambda: [x.delete("w2", i) for i in range(k)])
        st += ms(lambda: x.search(["w1", "w2"]))
    return dt / REPEAT, st / REPEAT


def row(label, vals):
    out(f"{label:<24}" + "".join(f"{v:>12.1f}" for v in vals))


out("執行時間比較（單位：ms，3 次平均）")
out(f"{'測試項目':<22}" + "".join(f"{n:>12}" for n, _ in SCHEMES))
row("新增 10,000 筆", [add_time(m, 10000) for _, m in SCHEMES])
row("搜尋（300 ∧ 3,000 筆）", [search_time(m, 300, 3000) for _, m in SCHEMES])
row("搜尋（3,000 ∧ 3,000 筆）", [search_time(m, 3000, 3000) for _, m in SCHEMES])
dels = [delete_time(m) for _, m in SCHEMES]
row("刪除 500 筆", [d for d, _ in dels])
row("刪除後搜尋", [s for _, s in dels])

# 折線圖用的數列
out()
out("新增時間（ms）")
ADD_N = [10, 100, 1000, 10000]
add_series = {name: [add_time(m, n) for n in ADD_N] for name, m in SCHEMES}
for i, n in enumerate(ADD_N):
    row(f"  {n} 筆", [add_series[name][i] for name, _ in SCHEMES])
out("兩個關鍵字搜尋時間（ms），w2 固定 3,000 筆")
SRC_N = [30, 300, 3000]
src_series = {name: [search_time(m, n, 3000) for n in SRC_N] for name, m in SCHEMES}
for i, n in enumerate(SRC_N):
    row(f"  w1 = {n} 筆", [src_series[name][i] for name, _ in SCHEMES])

# 同步的額外成本
sys.path.insert(0, os.path.join(ROOT, "CKSE_DL"))
from client import Client  # noqa: E402
from dellog import LogClient  # noqa: E402
from server import Server  # noqa: E402
from sync import SyncClient  # noqa: E402

out()
out("同步的額外成本：新增 1,000 筆（ms）")
for name, make in [("CKSE-DL", lambda: LogClient(Client(), Server())),
                   ("CKSE-DL + 同步", lambda: SyncClient(Client(), Server(), compact_every=1000))]:
    total = 0.0
    for _ in range(REPEAT):
        x = make()
        total += ms(lambda: [x.add("w", i) for i in range(1000)])
    out(f"  {name:<16}{total / REPEAT:>10.1f}")

os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
with open(os.path.join(HERE, "results", "bench.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    print("\n（沒有安裝 matplotlib，略過畫圖）")
else:
    fig_dir = os.path.join(ROOT, "docs", "figures")
    os.makedirs(fig_dir, exist_ok=True)
    style = {"ODXT": ("#8A8F98", 2), "CKSE": ("#9DB4EE", 2), "CKSE-DL": ("#1F4FD8", 3)}
    for fname, xs, series, title, xlabel in [
        ("bench_add.png", ADD_N, add_series, "Update time", "number of additions"),
        ("bench_search.png", SRC_N, src_series, "Two-keyword search time (w2 = 3,000)", "updates of w1"),
    ]:
        plt.figure(figsize=(5, 3.6))
        for name, ys in series.items():
            c, lw = style[name]
            plt.plot(xs, ys, marker="o", color=c, linewidth=lw, label=name)
        plt.xscale("log")
        plt.yscale("log")
        plt.xlabel(xlabel)
        plt.ylabel("ms")
        plt.title(title)
        plt.grid(True, which="major", alpha=0.3)
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(fig_dir, fname), dpi=150)
        plt.close()
    print("\n圖已存到 docs/figures/")
