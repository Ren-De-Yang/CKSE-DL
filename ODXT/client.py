import secrets

from crypto import F, Fp, N, encode_fields, g_pow, xor

IND_LEN = 8
OP = {"add": b"\x01", "del": b"\x02"}


class Client:
    def __init__(self):
        self.key_t = secrets.token_bytes(32)
        self.key_x = secrets.token_bytes(32)
        self.key_y = secrets.token_bytes(32)
        self.key_z = secrets.token_bytes(32)
        self.w = {}

    def update(self, operation: str, keyword: str, document_id: int):
        c = self.w.get(keyword, 0) + 1
        self.w[keyword] = c

        addr = F(self.key_t, encode_fields(keyword, c, 0))

        doc_op = document_id.to_bytes(IND_LEN, "big") + OP[operation]
        e_mask = F(self.key_t, encode_fields(keyword, c, 1), len(doc_op))
        e = xor(doc_op, e_mask)

        doc_op_hash = Fp(self.key_y, encode_fields(document_id, operation))
        key_c_hash = Fp(self.key_z, encode_fields(keyword, c))
        alpha = doc_op_hash * pow(key_c_hash, -1, N) % N

        key_hash = Fp(self.key_x, encode_fields(keyword))
        xtag = g_pow(key_hash * doc_op_hash % N)

        return addr, e, alpha.to_bytes(32, "big"), xtag

    def search_token(self, query: list[str]):
        ws = sorted(query, key=lambda w: self.w.get(w, 0))
        w1, xterms = ws[0], ws[1:]
        if w1 not in self.w:
            return None

        c = self.w[w1]

        addrs, xtoken = [], []
        for j in range(1, c + 1):
            addrs.append(F(self.key_t, encode_fields(w1, j, 0)))
            z = Fp(self.key_z, encode_fields(w1, j))
            row = [g_pow(Fp(self.key_x, encode_fields(wi)) * z % N) for wi in xterms]
            xtoken.append(row)

        return addrs, xtoken

    def resolve(self, val, query: list[str]) -> set[int]:
        n = len(query)
        w1 = sorted(query, key=lambda w: self.w.get(w, 0))[0]

        R = set()
        for cnt, e, j in sorted(val, key=lambda v: v[2]):
            doc_op = xor(e, F(self.key_t, encode_fields(w1, j, 1), len(e)))
            document_id = int.from_bytes(doc_op[:IND_LEN], "big")
            op = doc_op[IND_LEN:]

            if op == OP["add"] and cnt == n:
                R.add(document_id)
            elif op == OP["del"] and cnt > 0:
                R.discard(document_id)

        return R
