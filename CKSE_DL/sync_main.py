"""測試多裝置同步：兩台以上的裝置共用金鑰，透過雲端的加密差異記錄同步狀態表和 logged。

執行：python sync_main.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from client import Client  # noqa: E402
from server import Server  # noqa: E402
from sync import SyncClient  # noqa: E402

Q = ["海邊", "咖啡"]
PHOTO = 601
results = []


def check(name, got, want):
    ok = sorted(got) == sorted(want)
    results.append(ok)
    print(f"  {'通過' if ok else '失敗'}  {name:<30} 得到 {sorted(got)}   期望 {sorted(want)}")


def devices(n, server, **kw):
    first = Client()
    return [SyncClient(first if i == 0 else Client(first.keys), server, **kw) for i in range(n)]


print("[1] 兩台裝置交錯更新")
s = Server()
A, B = devices(2, s)
A.add("海邊", PHOTO)
A.add("咖啡", PHOTO)
B.add("海邊", 517)
check("B 搜尋（A 新增的看得到）", B.search(Q), [PHOTO])
check("A 搜尋海邊（B 新增的看得到）", A.search(["海邊"]), [PHOTO, 517])

A.delete("咖啡", PHOTO)
check("A 刪除咖啡後，B 搜尋", B.search(Q), [])
B.add("咖啡", PHOTO)
check("B 把咖啡加回後，A 搜尋", A.search(Q), [PHOTO])
B.delete("咖啡", PHOTO)
A.add("咖啡", PHOTO)
B.delete("咖啡", PHOTO)
check("B 刪、A 加、B 刪，A 搜尋", A.search(Q), [])
A.add("咖啡", PHOTO)
check("A 再加回，B 搜尋", B.search(Q), [PHOTO])

print()
print("[2] 對照：只同步狀態表、不同步 logged")
s2 = Server()
A2, B2 = devices(2, s2, sync_logged=False)
A2.add("海邊", PHOTO)
A2.add("咖啡", PHOTO)
A2.delete("咖啡", PHOTO)
B2.add("咖啡", PHOTO)  # B2 不知道這組被刪過，只送普通新增，沒寫日誌
got = A2.search(Q)
print(f"  加回後搜尋得到 {sorted(got)}，應該是 [{PHOTO}]"
      f" → {'搜不到，證明 logged 一定要同步' if not got else '（沒有重現）'}")
results.append(not got)

print()
print("[3] 兩台裝置同時更新（附條件寫入）")
s3 = Server()
A3, B3 = devices(2, s3)
A3.add("海邊", PHOTO)
B3.pull()
B3.before_commit = lambda: A3.add("咖啡", PHOTO)  # B3 寫入前，A3 先寫了
B3.add("海邊", 517)
check(f"B3 重做 {B3.retries} 次後，搜尋海邊", A3.search(["海邊"]), [PHOTO, 517])
check("兩邊的更新都在，搜尋海邊 ∧ 咖啡", B3.search(Q), [PHOTO])
results.append(B3.retries == 1)

print()
print("[4] 快照：差異太多時壓縮，新裝置加入")
s4 = Server()
A4, B4 = devices(2, s4, compact_every=30)
for i in range(40):
    A4.add("海邊", 1000 + i)
    if i % 2:
        B4.add("咖啡", 1000 + i)
for i in range(1, 40, 4):
    B4.delete("咖啡", 1000 + i)
C4 = SyncClient(Client(A4.client.keys), s4)
want = [1000 + i for i in range(40) if i % 4 == 3]
got = C4.search(Q)
ok = got == set(want)
results.append(ok)
print(f"  {'通過' if ok else '失敗'}  新裝置 C 搜尋海邊 ∧ 咖啡：得到 {len(got)} 張，期望 {len(want)} 張")
print(f"  雲端目前保留 {len(s4.diffs)} 筆差異，快照涵蓋前 {s4.base} 筆"
      f"（總共寫過 {s4.diff_count()} 筆）")
results.append(s4.base > 0)

print()
print("[5] 雲端看到的差異")
sizes = {len(b) for b in s.diffs}
print(f"  共 {len(s.diffs)} 筆，長度只有 {sorted(sizes)} bytes 一種，每次操作固定 3 筆")
results.append(len(sizes) == 1 and len(s.diffs) % 3 == 0)
s.diffs[0], s.diffs[1] = s.diffs[1], s.diffs[0]
D = SyncClient(Client(A.client.keys), s)
try:
    D.pull()
    tampered = False
except ValueError:
    tampered = True
print(f"  雲端把兩筆差異對調位置 → {'新裝置解密失敗，發現被竄改' if tampered else '沒有發現'}")
results.append(tampered)

print()
print(f"共 {len(results)} 項，通過 {sum(results)} 項")
