import secrets

from crypto import F, Fp, H, N, encode_fields, g_pow, xor

IND_LEN = 8  # 文件編號固定 8 bytes
OP = {"add": b"\x01", "del": b"\x02"}


class Client:
    def __init__(self):
        self.key_s = secrets.token_bytes(32)
        self.key_x = secrets.token_bytes(32)
        self.key_y = secrets.token_bytes(32)
        self.key_z = secrets.token_bytes(32)
        self.w = {}

    def _keys(self, keyword: str) -> tuple[bytes, bytes]:
        derived_key = F(
            self.key_s,
            keyword.encode(),
            output_len=64,
        )

        orange_key = derived_key[:32]
        black_key = derived_key[32:]

        return orange_key, black_key

    def update(self, operation: str, keyword: str, document_id: int) -> None:
        key_w, key_ws = self._keys(keyword)

        if keyword in self.w:
            s, c = self.w[keyword]
        else:
            s = secrets.token_bytes(32)
            c = 0
            self.w[keyword] = (s, c)

        s_new = secrets.token_bytes(32)
        self.w[keyword] = (s_new, c + 1)

        pos = H(1, key_w, s_new)

        cst = xor(s, H(3, key_w, s_new))

        doc_op = document_id.to_bytes(IND_LEN, "big") + OP[operation]
        counter_bytes = encode_fields(c + 1)
        e_mask = H(
            tag=2,
            key=key_ws,
            data=counter_bytes,
            output_len=len(doc_op),
        )
        e = xor(doc_op, e_mask)

        doc_hash = Fp(self.key_y, encode_fields(document_id))
        key_c_hash = Fp(self.key_z, encode_fields(keyword, c + 1))
        alpha = doc_hash * pow(key_c_hash, -1, N) % N

        key_op_hash = Fp(self.key_x, encode_fields(keyword, operation))
        xtag = g_pow(key_op_hash * doc_hash % N)

        return pos, cst, e, alpha.to_bytes(32, "big"), xtag

    def search_token(self, query: list[str]):
        ws = sorted(query, key=lambda w: self.w[w][1] if w in self.w else 0)
        w1, xterms = ws[0], ws[1:]
        if w1 not in self.w:
            return None

        s, c = self.w[w1]

        key_w, _ = self._keys(w1)

        xtoken = []
        for j in range(1, c + 1):
            z = Fp(self.key_z, encode_fields(w1, j))

            row = []
            for wi in xterms:
                add = g_pow(Fp(self.key_x, encode_fields(wi, "add")) * z % N)
                dele = g_pow(Fp(self.key_x, encode_fields(wi, "del")) * z % N)
                row.append((add, dele))

            xtoken.append(row)

        return key_w, s, c, xtoken

    def resolve(
        self,
        val: list[tuple[int, bytes, int]],
        query: list[str],
    ) -> set[int]:
        n = len(query)

        ws = sorted(query, key=lambda w: self.w[w][1] if w in self.w else 0)
        w1 = ws[0]
        _, key_ws = self._keys(w1)

        R = set()
        for cnt, e, j in sorted(val, key=lambda v: v[2]):
            doc_op = xor(e, H(2, key_ws, encode_fields(j), len(e)))

            document_id = int.from_bytes(doc_op[:IND_LEN], "big")
            op = doc_op[IND_LEN:]

            if op == OP["add"] and cnt == n:
                R.add(document_id)
            elif op == OP["del"] and document_id in R:
                R.discard(document_id)

        return R
