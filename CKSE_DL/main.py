import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from client import Client
from dellog import LOG, LogClient
from server import Server

Q = ["海邊", "咖啡"]
PHOTO = 601
results = []


def check(name, got, want):
    ok = sorted(got) == sorted(want)
    results.append(ok)
    print(f"  {'通過' if ok else '失敗'}  {name:<28} 得到 {sorted(got)}   期望 {sorted(want)}")


print("[CKSE + 刪除日誌]")
c, s = Client(), Server()
r = LogClient(c, s)

r.add("海邊", PHOTO)
r.add("咖啡", PHOTO)
r.add("海邊", 517)
check("起始", r.search(Q), [PHOTO])

n = r.delete("咖啡", PHOTO)
check(f"刪除咖啡（送出 {n} 筆）", r.search(Q), [])
check("只搜海邊", r.search(["海邊"]), [PHOTO, 517])

n = r.add("咖啡", PHOTO)
check(f"再加回咖啡（送出 {n} 筆）", r.search(Q), [PHOTO])

r.delete("咖啡", PHOTO)
r.add("咖啡", PHOTO)
r.delete("咖啡", PHOTO)
check("再刪、再加、再刪", r.search(Q), [])
r.add("咖啡", PHOTO)
check("最後再加回", r.search(Q), [PHOTO])

r.delete("海邊", PHOTO)
check("改刪海邊", r.search(Q), [])
check("只搜咖啡", r.search(["咖啡"]), [PHOTO])

r.add("海邊", PHOTO)
check("海邊也加回來", r.search(Q), [PHOTO])

print()
print(f"  搜尋時每張候選的檢查券：{len(c.search_token(Q)[3][0])} 張（原本 CKSE 是 2 張）")
print(f"  貼紙箱裡的貼紙：{len(s.X)} 張（刪除、再加回都沒有再送貼紙）")
print()
print(f"共 {len(results)} 項，通過 {sum(results)} 項")
