from crypto import H, pow_point, xor


class Server:
    def __init__(self):
        self.T = {}
        self.X = set()

    def store(self, msg):
        pos, cst, e, alpha, xtag = msg
        self.T[pos] = (cst, e, alpha)
        self.X.add(xtag)

    def search(self, token):
        if token is None:
            return []

        key_w, s, c, xtoken = token

        val = []
        for j in range(c, 0, -1):
            count = 1

            pos = H(1, key_w, s)

            cst, e, alpha = self.T[pos]
            alpha = int.from_bytes(alpha, "big")

            for add, dele in xtoken[j - 1]:
                if (
                    pow_point(add, alpha) in self.X
                    and pow_point(dele, alpha) not in self.X
                ):
                    count += 1

            val.append((count, e, j))

            s = xor(cst, H(3, key_w, s))

        return val
