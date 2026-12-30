# CKSE-DL：支援刪除與多裝置同步的多關鍵字可搜尋加密

密碼學期末專題｜楊仁德 M1506920

## 1. 研究目的

可搜尋加密讓使用者把資料加密後放到雲端，之後仍能用關鍵字搜尋，雲端卻看不到資料與關鍵字。
CKSE（Peng et al., 2025）是一個支援多關鍵字搜尋與刪除的動態可搜尋加密方案，但它有一個錯誤：
**同一份文件的關鍵字被刪除後再加回，搜尋時會找不到這份文件**。原因是 CKSE 的交叉標籤是固定值，
加回後雲端同時存在「新增」與「刪除」兩個標籤，文件被誤判為不符合。

本專題要解決兩個問題：

1. 讓刪除後再加回的文件仍能被正確搜尋到。
2. 使用者有多台裝置時，同步客戶端狀態，而不讓雲端多知道更新的是哪個關鍵字。

## 2. 參考論文

- **CKSE**：T. Peng et al., "An efficient conjunctive keyword searchable encryption for cloud-based IoT systems," *Digital Communications and Networks*, vol. 11, no. 4, pp. 1293–1304, 2025.（本專題的基礎方案）
- **ODXT**：S. Patranabis and D. Mukhopadhyay, "Forward and backward private conjunctive searchable symmetric encryption," in *Proc. NDSS*, 2021.（對照組）
- **OXT**：D. Cash, S. Jarecki, C. Jutla, H. Krawczyk, M.-C. Roşu, and M. Steiner, "Highly-scalable searchable symmetric encryption with support for Boolean queries," in *CRYPTO 2013*, LNCS vol. 8042, pp. 353–373.
- **前向／後向隱私**：R. Bost, B. Minaud, and O. Ohrimenko, "Forward and backward private searchable encryption from constrained cryptographic primitives," in *Proc. ACM CCS*, 2017, pp. 1465–1482.

完整參考文獻見技術報告。

## 3. 系統架構

![系統元件](docs/figures/system_components.png)

三方模型：資料擁有者與使用者（合稱客戶端）把加密的索引放到雲端；雲端只依照搜尋令牌在密文上比對。
程式中客戶端與雲端分成兩個類別（`client.py`、`server.py`），圖形介面版本則是兩個獨立的程式，用 socket 通訊。

```
CKSE/                 根目錄
├─ README.md          本檔案
├─ requirements.txt   Python 套件
├─ ODXT/              對照組：ODXT（依論文實作）
├─ CKSE/              基礎方案：CKSE（依論文實作）
├─ CKSE_DL/           本研究的方法 CKSE-DL
│  ├─ crypto.py       PRF（AES-CMAC）、雜湊（SHA-256）、secp256k1 上的 g 次方
│  ├─ client.py       客戶端：產生索引項目、交叉標籤、搜尋令牌，解密結果
│  ├─ server.py       雲端：存放索引表 T、交叉標籤集合 X，沿狀態鏈搜尋、走訪日誌鏈
│  ├─ dellog.py       刪除日誌：刪除與加回寫入 w‖log，搜尋時排除最後一筆為刪除的文件
│  ├─ sync.py         多裝置同步：加密、固定長度的同步日誌 D
│  ├─ main.py         刪除日誌的正確性測試
│  └─ sync_main.py    多裝置同步的正確性測試
├─ CKSE_DL_GUI/       圖形介面展示（雲端＋多台裝置），core/ 為 CKSE_DL 的同一份程式
├─ experiments/       實驗腳本與結果紀錄
│  ├─ compare.py      三種方法在刪除、加回情境下的搜尋結果
│  ├─ bench.py        效能實驗（報告表 4.2）
│  └─ results/        執行紀錄
└─ docs/
   ├─ protocol.md     協定規格（演算法、資料格式、同步日誌）
   ├─ results.md      實驗結果、截圖與安全性分析
   └─ figures/        圖片
```

## 4. 方法

CKSE-DL 沿用 ODXT／CKSE 的兩個元件，加上本研究提出的兩個元件：

| 元件 | 來源 | 作用 |
|---|---|---|
| 狀態鏈 | ODXT、CKSE | 每個關鍵字一條鏈，每次更新新增一筆索引項目，位置由隨機狀態決定（前向隱私） |
| 交叉標籤 | ODXT、CKSE | 多關鍵字搜尋時，雲端沿著一個關鍵字的鏈取出候選，用交叉標籤檢查其他關鍵字 |
| **刪除日誌** | 本研究 | 交叉標籤只在第一次新增時產生；之後的刪除與加回改寫入該關鍵字的日誌鏈 `w‖log`，搜尋時排除日誌中最後一筆為刪除的文件 |
| **同步日誌** | 本研究 | 狀態表 W 與刪除紀錄集合 L 的變動加密後附加到雲端的同步日誌，每次固定 3 筆、長度相同 |

![更新與搜尋流程](docs/figures/flow_update_search.png)

詳細的演算法與資料格式見 [`docs/protocol.md`](docs/protocol.md)。

## 5. 研究成果與限制

**成果**

- CKSE-DL 在新增、刪除、加回三種情境都回傳正確結果；ODXT 刪除後仍會找到，CKSE 加回後找不到。
- 搜尋時每個候選只需檢查一個交叉標籤，搜尋比 CKSE 快約 40%；代價是刪除要多寫一筆日誌，比 CKSE 慢約 44%。
- 多裝置同步：新裝置下載同步日誌即可得到一致的結果，雲端只看到等長的密文。
- 圖形介面：雲端與兩台裝置交錯操作，結果正確（截圖見 `docs/results.md`）。

**限制**

- 雲端走訪日誌鏈時，會知道其他查詢關鍵字的刪除與加回次數及時間。
- 第一次新增與其他更新的上傳形式不同，雲端可分辨一次更新是否為第一次新增（可用假項目補齊消除）。
- 本地的 L 與日誌鏈只增不減，需定期整理。
- 假設同一時間只有一台裝置更新；同時更新的衝突處理留待未來研究。
- 目前為單機 Python 原型，雲端與裝置在同一台電腦上執行。

## 6. 執行與驗證

### 環境

- Python 3.10（環境；3.13 也測試過）
- Windows 10/11（圖形介面需要 Edge WebView2，Windows 通常已內建）

### 安裝

```bash
pip install -r requirements.txt
# 畫效能圖才需要：pip install matplotlib
```

### 執行與預期結果

所有指令都在專案根目錄執行。

| 指令 | 測試內容 | 預期輸出 |
|---|---|---|
| `python CKSE_DL/main.py` | CKSE-DL：新增、刪除、加回、多次刪加後搜尋「海邊 ∧ 咖啡」 | 9 項全部「通過」，最後一行 `共 9 項，通過 9 項` |
| `python CKSE_DL/sync_main.py` | 多台裝置交錯更新、不同步 L 的反例、快照、密文長度、竄改偵測 | `共 14 項，通過 14 項` |
| `python experiments/compare.py` | 三種方法在同一情境的結果 | ODXT 刪除後仍有 601；CKSE 加回後沒有 601；CKSE-DL 三步都等於期望 |
| `python experiments/bench.py` | 效能實驗 | 印出報告表 4.2 的各項時間，並存到 `experiments/results/bench.txt` |
| `cd ODXT && python main.py` | ODXT 範例 | 刪除後仍印出 `{3}`（ODXT 的錯誤） |
| `cd CKSE && python main.py` | CKSE 範例 | `{3}` |

`compare.py` 的測試輸入與預期輸出：

```
文件 601、517、230 加上「海邊」，601、230 加上「咖啡」，查詢「海邊 ∧ 咖啡」
起始            期望 [230, 601]
刪 601 的咖啡   期望 [230]
再加回咖啡      期望 [230, 601]
```

### 圖形介面

```bash
cd CKSE_DL_GUI
python server.py      # 先開雲端
python device.py      # 再開裝置，可開多個（第一台會產生 keys.bin，之後的裝置共用金鑰）
```

操作與自動展示方式見 `CKSE_DL_GUI/README.md`。

## 7. 本人貢獻

| 項目 | 內容 | 撰寫者 |
|---|---|---|
| 研究問題 | 發現 CKSE 刪除後再加回會出錯，並以測試重現 | 本人 |
| 方法設計 | 刪除日誌（交叉標籤只在第一次新增產生、刪除與加回寫入日誌鏈、本地 L）、多裝置同步的需求與 L 必須同步的分析、安全性分析 | 本人 |
| `ODXT/`、`CKSE/` | 依論文實作兩個方案 | 本人 |
| `CKSE_DL/crypto.py`、`client.py`、`server.py` | 以作者的 CKSE 程式為基礎修改（交叉標籤只在第一次新增產生、搜尋改為一個交叉令牌、雲端走訪日誌鏈） | 本人，AI 協助修改 |
| `CKSE_DL/dellog.py`、`sync.py`、`main.py`、`sync_main.py` | 依本人的設計實作刪除日誌、同步日誌與測試 | AI 協助撰寫，本人審查與測試 |
| `CKSE_DL_GUI/` | 本人製作圖形介面 | AI 協助撰寫，本人審查與測試 |
| `experiments/` | 正確性比較與效能實驗腳本 | AI 協助撰寫，本人決定實驗設計並執行 |
| 報告、影片 | 技術報告與專題影片 | 本人撰寫，AI 協助文字潤飾、繪圖與動畫製作 |

程式中「AI 協助」指使用 Claude 產生或修改程式碼；所有程式皆由作者執行測試並確認結果。
