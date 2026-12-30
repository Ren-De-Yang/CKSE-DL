"""多裝置同步客戶端狀態：在刪除日誌（dellog.py）外面再加一層。

要同步的客戶端狀態有兩部分：
  - 狀態表 w：每個關鍵字（含日誌鏈 w + LOG）的最新 (s, c)
  - 刪除記錄集合 logged：做過刪除的 (關鍵字, 文件)

做法：
  - 雲端放一條「只能往後加」的加密差異記錄，不是一張可以改位置的表。
  - 每次更新或搜尋前，先下載上次看到之後的新差異（pull）。
  - 一次操作固定上傳 3 筆差異，不夠就補假的；每筆長度相同、用 AES-GCM 隨機加密，
    雲端分不出是哪個關鍵字、是新增還是刪除，也分不出是不是同一個關鍵字。
  - 寫入用附條件寫入：如果別台裝置先寫了，就放棄這次，重新同步後再做一次。
  - 差異太多時上傳加密快照，雲端可以丟掉舊差異，新裝置只要下載快照 + 之後的差異。
"""

import secrets
import struct

from Crypto.Cipher import AES

from crypto import F
from dellog import LOG, LogClient

KW_MAX = 64                       # 關鍵字（含日誌後綴）最長 64 bytes
RECORD = struct.Struct(">BB64s32sIQ")  # 種類、關鍵字長度、關鍵字、s、c、文件編號
PER_OP = 3                        # 一次操作最多：兩條鏈的狀態 + 一筆 logged
DUMMY, STATE, LOGGED = 0, 1, 2
SNAP_BLOCK = 4096                 # 快照補到 4 KB 的倍數


class SyncClient(LogClient):
    def __init__(self, client, server, compact_every=64, sync_logged=True):
        super().__init__(client, server)
        self.key_sync = F(client.key_s, b"sync")
        self.seen = 0                  # 已經套用到第幾筆差異
        self.compact_every = compact_every
        self.sync_logged = sync_logged  # 只有示範「不同步 logged 會出錯」時才設 False
        self.retries = 0
        self.before_commit = None      # 測試用：模擬別台裝置在這時候插隊
        self._pending = None

    # ---------- 加密差異 ----------

    def _seal(self, plain, aad):
        nonce = secrets.token_bytes(12)
        cipher = AES.new(self.key_sync, AES.MODE_GCM, nonce=nonce)
        cipher.update(aad)
        ct, tag = cipher.encrypt_and_digest(plain)
        return nonce + ct + tag

    def _open(self, blob, aad):
        cipher = AES.new(self.key_sync, AES.MODE_GCM, nonce=blob[:12])
        cipher.update(aad)
        return cipher.decrypt_and_verify(blob[12:-16], blob[-16:])  # 被改、被換位置會直接報錯

    def _record(self, kind, keyword="", s=b"", c=0, doc=0):
        if kind == DUMMY:
            return RECORD.pack(DUMMY, 0, secrets.token_bytes(64), secrets.token_bytes(32), 0, 0)
        kw = keyword.encode()
        if len(kw) > KW_MAX:
            raise ValueError("關鍵字太長")
        return RECORD.pack(kind, len(kw), kw, s, c, doc)

    def _apply(self, plain):
        kind, n, kw, s, c, doc = RECORD.unpack(plain)
        keyword = kw[:n].decode()
        if kind == STATE:
            self.client.w[keyword] = (s, c)
        elif kind == LOGGED:
            self.logged.add((keyword, doc))

    # ---------- 同步 ----------

    def pull(self):
        base, snap = self.server.get_snapshot()
        if self.seen < base:  # 落後太多，舊差異已經被快照取代
            self._load_snapshot(base, snap)
        for i, blob in self.server.fetch_diffs(self.seen):
            self._apply(self._open(blob, b"diff" + i.to_bytes(8, "big")))
            self.seen = i + 1

    def _snapshot_bytes(self):
        rows = [self._record(STATE, w, s, c) for w, (s, c) in self.client.w.items()]
        rows += [self._record(LOGGED, w, doc=d) for w, d in self.logged]
        plain = struct.pack(">I", len(rows)) + b"".join(rows)
        return plain + bytes(-len(plain) % SNAP_BLOCK)

    def _load_snapshot(self, base, blob):
        plain = self._open(blob, b"snap" + base.to_bytes(8, "big"))
        (n,) = struct.unpack(">I", plain[:4])
        self.client.w, self.logged = {}, set()
        for k in range(n):
            self._apply(plain[4 + k * RECORD.size: 4 + (k + 1) * RECORD.size])
        self.seen = base

    def _maybe_compact(self):
        base, _ = self.server.get_snapshot()
        if self.seen - base >= self.compact_every:
            blob = self._seal(self._snapshot_bytes(), b"snap" + self.seen.to_bytes(8, "big"))
            self.server.put_snapshot(self.seen, blob)

    # ---------- 更新：先同步 → 在本地算好 → 附條件寫入，失敗就還原重來 ----------

    def _send(self, op, keyword, document_id, sticker=True):
        self._pending.append(self.client.update(op, keyword, document_id, sticker))
        return 1

    def _run(self, op, keyword, photo):
        while True:
            self.pull()
            touched = [keyword, keyword + LOG]
            old = {k: self.client.w.get(k) for k in touched}
            was_logged = (keyword, photo) in self.logged

            self._pending = []
            n = getattr(LogClient, op)(self, keyword, photo)

            records = [self._record(STATE, k, *self.client.w[k])
                       for k in touched if self.client.w.get(k) != old[k]]
            if self.sync_logged and not was_logged and (keyword, photo) in self.logged:
                records.append(self._record(LOGGED, keyword, doc=photo))
            records += [self._record(DUMMY)] * (PER_OP - len(records))
            blobs = [self._seal(r, b"diff" + (self.seen + k).to_bytes(8, "big"))
                     for k, r in enumerate(records)]

            # 先放索引項目、再寫差異：別台裝置一看到差異，索引一定已經在雲端
            for msg in self._pending:
                self.server.store(msg)
            if self.before_commit:
                hook, self.before_commit = self.before_commit, None
                hook()
            if self.server.append_diffs(self.seen, blobs):
                self.seen += len(blobs)
                self._maybe_compact()
                return n

            # 別台裝置先寫了：還原本地狀態，剛才放上去的索引項目沒有差異指向它，之後也不會被走到
            self.retries += 1
            for k, v in old.items():
                if v is None:
                    self.client.w.pop(k, None)
                else:
                    self.client.w[k] = v
            if not was_logged:
                self.logged.discard((keyword, photo))

    def add(self, keyword, photo):
        return self._run("add", keyword, photo)

    def delete(self, keyword, photo):
        return self._run("delete", keyword, photo)

    def search(self, query):
        self.pull()
        return super().search(query)
