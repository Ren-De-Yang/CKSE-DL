from crypto import H, pow_point, xor


class Server:
    def __init__(self):
        self.T = {}
        self.X = set()
        # 狀態同步用：只能往後加的加密差異記錄 + 最近一次快照
        self.diffs = []    # 第 base 筆之後的差異
        self.base = 0      # 快照涵蓋到第幾筆
        self.snapshot = None

    def store(self, msg):
        pos, cst, e, alpha, xtag = msg
        self.T[pos] = (cst, e, alpha)
        if xtag is not None:
            self.X.add(xtag)

    def _walk(self, key_w, s, c):
        for j in range(c, 0, -1):
            pos = H(1, key_w, s)
            cst, e, alpha = self.T[pos]
            yield j, e, alpha
            s = xor(cst, H(3, key_w, s))

    def search(self, token, logs=()):
        if token is None:
            return [], []

        key_w, s, c, xtoken = token
        val = []
        for j, e, alpha in self._walk(key_w, s, c):
            alpha = int.from_bytes(alpha, "big")
            count = 1 + sum(pow_point(x, alpha) in self.X for x in xtoken[j - 1])
            val.append((count, e, j))

        log_val = [[(e, j) for j, e, _ in self._walk(*lt)] for lt in logs]
        return val, log_val

    # ---------- 狀態同步（雲端只存密文，看不懂內容） ----------

    def diff_count(self):
        return self.base + len(self.diffs)

    def append_diffs(self, expected, blobs):
        """附條件寫入：只有在目前筆數 == expected 時才接受，否則代表有別台裝置先寫了。"""
        if expected != self.diff_count():
            return False
        self.diffs.extend(blobs)
        return True

    def fetch_diffs(self, since):
        start = max(since, self.base)
        return [(i, self.diffs[i - self.base]) for i in range(start, self.diff_count())]

    def get_snapshot(self):
        return self.base, self.snapshot

    def put_snapshot(self, index, blob):
        """快照涵蓋前 index 筆差異；收下後把那些差異丟掉。"""
        if not self.base < index <= self.diff_count():
            return False
        self.diffs = self.diffs[index - self.base:]
        self.base = index
        self.snapshot = blob
        return True
