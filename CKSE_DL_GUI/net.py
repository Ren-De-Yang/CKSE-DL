"""裝置與雲端之間的通訊：每則訊息 = 4 bytes 長度 + JSON。

JSON 不能直接放 bytes，所以 bytes 轉成 {"$b": base64}；tuple 會變成 list。
"""

import base64
import json
import socket
import struct

HEADER = struct.Struct(">I")
MAX_MSG = 64 * 1024 * 1024


def _encode(obj):
    if isinstance(obj, (bytes, bytearray)):
        return {"$b": base64.b64encode(obj).decode()}
    if isinstance(obj, (list, tuple, set)):
        return [_encode(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _encode(v) for k, v in obj.items()}
    return obj


def _decode(obj):
    if isinstance(obj, dict):
        if set(obj) == {"$b"}:
            return base64.b64decode(obj["$b"])
        return {k: _decode(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_decode(x) for x in obj]
    return obj


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    data = bytearray()
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise ConnectionError("連線已中斷")
        data.extend(chunk)
    return bytes(data)


def send_msg(sock: socket.socket, obj):
    body = json.dumps(_encode(obj)).encode("utf-8")
    sock.sendall(HEADER.pack(len(body)) + body)


def recv_msg(sock: socket.socket):
    (n,) = HEADER.unpack(_recv_exact(sock, HEADER.size))
    if n > MAX_MSG:
        raise ConnectionError("訊息太大")
    return _decode(json.loads(_recv_exact(sock, n).decode("utf-8")))


class RemoteServer:
    """裝置端用的雲端代理：介面和 core/server.py 的 Server 一樣，
    所以 SyncClient 不用改，直接把它當成雲端使用。"""

    METHODS = ("store", "search", "diff_count", "append_diffs",
               "fetch_diffs", "get_snapshot", "put_snapshot")

    def __init__(self, ip: str, port: int):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((ip, port))

    def _call(self, method, *args):
        send_msg(self.sock, {"m": method, "a": list(args)})
        reply = recv_msg(self.sock)
        if reply.get("err"):
            raise RuntimeError(reply["err"])
        return reply["r"]

    def __getattr__(self, name):
        if name in self.METHODS:
            return lambda *args: self._call(name, *args)
        raise AttributeError(name)

    def close(self):
        self.sock.close()
