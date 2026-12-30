# CKSE-DL GUI

仿照 lab8-1 的架構：Python（pywebview + socket）當後端，`gui/` 底下是 Vite + React + TypeScript 的前端。

- `server.py`：雲端。畫面顯示雲端實際存的東西（索引表 T、交叉標籤集合 X、同步日誌 D），只有密文。
- `device.py`：使用者的裝置。可以新增、刪除、搜尋；可同時開多個，模擬多裝置同步。
- `net.py`：裝置和雲端之間的通訊（長度 + JSON），`RemoteServer` 讓 `SyncClient` 把遠端雲端當成本地 `Server` 用。
- `core/`：CKSE-DL 本體（crypto、client、dellog、sync、server），和上一層的 `CKSE_DL/` 相同。

## 執行

```bash
pip install -r ../requirements.txt   # 套件清單在上一層的 requirements.txt
python server.py      # 先開雲端
python device.py      # 再開裝置，可以開好幾個
```

第一台裝置會在這個資料夾產生 `keys.bin`，之後開的裝置讀同一份金鑰，代表同一個使用者的多台裝置。
想重新開始就把雲端關掉、刪除 `keys.bin`。

## 修改前端

```bash
cd gui/device     # 或 gui/server
npm install
npm run dev       # 開發時把 device.py / server.py 的 IS_DEV 改成 True
npm run build     # 產生 dist/，IS_DEV = False 時讀這個
```
