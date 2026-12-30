import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 專案根目錄


def load(folder, extra=()):
    path = os.path.join(ROOT, folder)
    names = ["crypto", "client", "server", *extra]
    mods = {}
    for name in names:
        spec = importlib.util.spec_from_file_location(name, os.path.join(path, name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        mods[name] = mod
    for name in names:
        del sys.modules[name]
    return mods


class Plain:
    def __init__(self, m):
        self.c, self.s = m["client"].Client(), m["server"].Server()

    def add(self, w, d):
        self.s.store(self.c.update("add", w, d))

    def delete(self, w, d):
        self.s.store(self.c.update("del", w, d))

    def search(self, q):
        return sorted(self.c.resolve(self.s.search(self.c.search_token(q)), q))


class Mine:
    def __init__(self, m):
        self.r = m["dellog"].LogClient(m["client"].Client(), m["server"].Server())

    def add(self, w, d):
        self.r.add(w, d)

    def delete(self, w, d):
        self.r.delete(w, d)

    def search(self, q):
        return sorted(self.r.search(q))


def run(name, x):
    q = ["海邊", "咖啡"]
    for d in [601, 517, 230]:
        x.add("海邊", d)
    for d in [601, 230]:
        x.add("咖啡", d)
    print(f"[{name}] 起始          {x.search(q)}   期望 [230, 601]")
    x.delete("咖啡", 601)
    print(f"[{name}] 刪 601 的咖啡 {x.search(q)}   期望 [230]")
    x.add("咖啡", 601)
    print(f"[{name}] 再加回咖啡    {x.search(q)}   期望 [230, 601]")
    print()


if __name__ == "__main__":
    run("ODXT", Plain(load("ODXT")))
    run("CKSE", Plain(load("CKSE")))
    run("CKSE-DL", Mine(load("CKSE_DL", ["dellog"])))
