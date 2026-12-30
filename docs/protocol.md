# CKSE-DL 協定規格

本文件說明 CKSE-DL 的符號、資料格式與演算法，對應程式在 `CKSE_DL/`。
狀態鏈與交叉標籤沿用 ODXT／CKSE；**刪除日誌**與**同步日誌**為本研究提出（見 README「本人貢獻」）。

## 1. 符號與密碼元件

| 符號 | 說明 | 程式 |
|---|---|---|
| `w`、`ind` | 關鍵字、文件編號（8 bytes） | |
| `op` | `add`（0x01）或 `del`（0x02） | `client.OP` |
| `K_S, K_X, K_Y, K_Z` | 四把 32 bytes 金鑰，同一使用者的裝置共用 | `Client.keys` |
| `F(k, x)` | PRF，AES-CMAC，用計數器延長輸出 | `crypto.F` |
| `Fp(k, x)` | 把 `F` 的 48 bytes 輸出取 mod N，N 為 secp256k1 的群階 | `crypto.Fp` |
| `H_i(k, x)` | SHA-256(i ‖ 計數器 ‖ k ‖ x)，i = 1, 2, 3 分別用於位置、加密、狀態 | `crypto.H` |
| `g^x` | secp256k1 生成元的 x 倍點（33 bytes 壓縮格式） | `crypto.g_pow` |
| `W[w] = (s, c)` | 狀態表：關鍵字目前的狀態 s（32 bytes）與更新次數 c | `Client.w` |
| `L` | 刪除紀錄集合：曾被刪除過的 (w, ind) | `LogClient.logged` |
| `w‖log` | w 的刪除日誌鏈，程式中的關鍵字為 `w + "\x00log"` | `dellog.LOG` |
| `T`、`X` | 雲端的索引表、交叉標籤集合 | `Server.T`、`Server.X` |
| `D` | 雲端的同步日誌（只能往後加） | `Server.diffs` |

每個關鍵字的兩把子金鑰：`(K_w, K'_w) = F(K_S, w)` 的前後 32 bytes。

## 2. 索引項目（狀態鏈）

更新關鍵字 w 一次時（`Client.update`）：

```
(s, c) ← W[w]                         （新關鍵字：s 隨機、c = 0）
s' ← 隨機 32 bytes；W[w] ← (s', c+1)
addr ← H1(K_w, s')                    雲端存放位置
cst  ← s ⊕ H3(K_w, s')                藏住前一個狀態，搜尋時才解得開
e    ← (ind ‖ op) ⊕ H2(K'_w, c+1)     9 bytes
α    ← Fp(K_Y, ind) · Fp(K_Z, w ‖ c+1)^(-1)  mod N
```

雲端存 `T[addr] = (cst, e, α)`。只有拿到最新狀態 s' 的人能算出 addr，並一路往回解出前面的狀態。

## 3. 交叉標籤（只在第一次新增時產生）

```
xtag = g^( Fp(K_X, w) · Fp(K_Y, ind) )
```

CKSE 的交叉標籤包含 op，新增與刪除各一個；CKSE-DL 的交叉標籤**不含 op**，代表「ind 曾經帶有 w」，
而且只在 (w, ind) ∉ L 的第一次新增時送出。

## 4. 演算法

### 演算法 1：更新 Update(op, w, ind)（`dellog.LogClient` + `sync.SyncClient`）

```
1  Sync()                                   下載其他裝置的更新，同步 W 與 L
2  在 w 的狀態鏈新增一筆索引項目
3  if op = add and (w, ind) ∉ L then        第一次新增
4      產生交叉標籤 xtag
5  else                                     刪除或加回
6      在日誌鏈 w‖log 新增一筆紀錄（同樣是索引項目，不產生交叉標籤）
7      if op = del then L ← L ∪ {(w, ind)}
8  上傳索引項目與交叉標籤，並把 W 與 L 的變動加密附加到 D
```

### 演算法 2：搜尋 Search(w1 ∧ … ∧ wn)（`LogClient.search`、`Server.search`）

```
客戶端
1  Sync()；令 w1 為更新次數最少的關鍵字
2  z_j = Fp(K_Z, w1 ‖ j)，xtoken[j][i] = g^( Fp(K_X, wi) · z_j )，j = 1..c，i = 2..n
3  送出 (K_w1, s, c, xtoken) 與每個 wi‖log 的 (K, s, c)
雲端
4  for j = c downto 1：(cst, e, α) ← T[H1(K_w1, s)]
5      cnt ← 1 + |{ i : xtoken[j][i]^α ∈ X }|；s ← cst ⊕ H3(K_w1, s)
6  以相同方式走訪各日誌鏈；回傳每筆 (e, cnt, j) 與日誌紀錄
客戶端
7  依 j 由小到大解密 e 得到 ind‖op：op = add 且 cnt = n 則加入 R；op = del 則自 R 移除
8  自 R 移除在任一日誌鏈中最後一筆為 del 的文件
9  return R
```

**正確性（第 5 行）**：

```
xtoken[j][i]^α = g^( Fp(K_X, wi) · z_j · Fp(K_Y, ind) · z_j^(-1) ) = g^( Fp(K_X, wi) · Fp(K_Y, ind) ) = xtag(wi, ind)
```

所以只要 (wi, ind) 曾經新增過，雲端就找得到對應的交叉標籤；它是否「目前」還帶有 wi，由第 8 行的日誌決定。

**為什麼加回不會出錯**：CKSE 加回時，雲端同時有 add 與 del 兩個固定的標籤，永遠判定為已刪除。
CKSE-DL 加回時不送新的交叉標籤，只在日誌鏈多一筆 add，搜尋看日誌的最後一筆，所以結果跟著最新狀態走。

## 5. 同步日誌（`sync.py`）

多台裝置共用金鑰，但各自保存 W 與 L。每次更新時，把變動寫成固定格式的紀錄，加密後附加到雲端的 D：

| 欄位 | 長度 | 說明 |
|---|---|---|
| kind | 1 B | 0 假紀錄、1 狀態（W 的一個關鍵字）、2 刪除紀錄（L 的一個組合） |
| 關鍵字長度 | 1 B | |
| 關鍵字 | 64 B | 不足補 0；含 `\x00log` 後綴，最長 64 bytes |
| s | 32 B | 狀態 |
| c | 4 B | 更新次數 |
| ind | 8 B | 文件編號（kind = 2 時使用） |

- 明文 110 bytes，以 AES-GCM 加密：12 bytes 隨機 nonce ＋ 110 bytes 密文 ＋ 16 bytes 標籤 = **138 bytes**。
- 金鑰 `K_D = F(K_S, "sync")`；附加資料（AAD）為 `"diff" ‖ 紀錄序號`，雲端對調或竄改紀錄會解密失敗。
- **每次更新固定 3 筆**（主鏈狀態、日誌鏈狀態、L 的新增），不足補假紀錄，雲端分不出更新的是哪個關鍵字或操作。
- 客戶端記錄已套用到第幾筆（`seen`），每次更新或搜尋前先下載之後的紀錄並套用。
- 先存索引項目、再附加同步紀錄，確保其他裝置看到紀錄時索引已在雲端。
- 每 64 筆上傳一次加密快照（補到 4 KB 的倍數），雲端可丟掉舊紀錄，新裝置只需下載快照與之後的紀錄。
- 程式另外有附條件寫入（只有在雲端筆數等於預期時才接受），但本研究的分析假設同一時間只有一台裝置更新。

**L 必須同步**：若只同步 W，另一台裝置不知道 (w, ind) 曾被刪除，加回時會走「第一次新增」，
不寫日誌，搜尋時日誌最後一筆仍是 del，文件會被排除。`sync_main.py` 的第 2 項測試重現了這個錯誤。

## 6. 圖形介面的通訊格式（`CKSE_DL_GUI/net.py`）

每則訊息為「4 bytes 長度（big-endian）＋ UTF-8 JSON」。bytes 以 `{"$b": base64}` 表示。

- 請求：`{"m": 方法名稱, "a": [參數...]}`，方法為 `store`、`search`、`diff_count`、`append_diffs`、`fetch_diffs`、`get_snapshot`、`put_snapshot`。
- 回應：`{"r": 結果}` 或 `{"err": 訊息}`。

裝置端的 `RemoteServer` 提供與 `Server` 相同的介面，因此 `SyncClient` 不需修改即可透過網路使用。
