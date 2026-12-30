from crypto import pow_point


class Server:
    def __init__(self):
        self.T = {}
        self.X = set()

    def store(self, msg):
        addr, e, alpha, xtag = msg
        self.T[addr] = (e, alpha)
        self.X.add(xtag)

    def search(self, token):
        if token is None:
            return []

        addrs, xtoken = token

        val = []
        for j in range(len(addrs), 0, -1):
            e, alpha = self.T[addrs[j - 1]]
            alpha = int.from_bytes(alpha, "big")

            count = 1
            for xt in xtoken[j - 1]:
                if pow_point(xt, alpha) in self.X:
                    count += 1

            val.append((count, e, j))

        return val
