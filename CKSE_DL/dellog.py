from crypto import H, encode_fields, xor

IND_LEN = 8
LOG = "\x00log"


class LogClient:
    def __init__(self, client, server):
        self.client = client
        self.server = server
        self.logged = set()

    def _send(self, op, keyword, document_id, sticker=True):
        self.server.store(self.client.update(op, keyword, document_id, sticker))
        return 1

    def add(self, keyword, photo):
        if (keyword, photo) not in self.logged:
            return self._send("add", keyword, photo)
        n = self._send("add", keyword, photo, sticker=False)
        n += self._send("add", keyword + LOG, photo, sticker=False)
        return n

    def delete(self, keyword, photo):
        n = self._send("del", keyword, photo)
        n += self._send("del", keyword + LOG, photo)
        self.logged.add((keyword, photo))
        return n

    def _log_token(self, keyword):
        w = keyword + LOG
        if w not in self.client.w:
            return None
        key_w, _ = self.client._keys(w)
        s, c = self.client.w[w]
        return key_w, s, c

    def _read_log(self, keyword, entries):
        _, key_ws = self.client._keys(keyword + LOG)
        seen, alive = set(), set()
        for e, j in sorted(entries, key=lambda v: v[1]):
            doc_op = xor(e, H(2, key_ws, encode_fields(j), len(e)))
            doc = int.from_bytes(doc_op[:IND_LEN], "big")
            seen.add(doc)
            if doc_op[IND_LEN:] == b"\x01":
                alive.add(doc)
            else:
                alive.discard(doc)
        return seen, alive

    def search(self, query):
        token = self.client.search_token(query)
        if token is None:
            return set()
        ws = sorted(query, key=lambda w: self.client.w[w][1] if w in self.client.w else 0)
        xterms = [w for w in ws[1:] if self._log_token(w)]
        val, logs = self.server.search(token, [self._log_token(w) for w in xterms])
        result = self.client.resolve(val, query)
        for w, entries in zip(xterms, logs):
            seen, alive = self._read_log(w, entries)
            result = {d for d in result if d not in seen or d in alive}
        return result
