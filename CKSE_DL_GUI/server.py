import argparse
import json
import os
import select
import socket
import sys

import webview

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "core"))

from net import recv_msg, send_msg  # noqa: E402
from server import Server  # noqa: E402  (core/server.py：雲端的 CKSE-DL 邏輯)

SERVER_PORT = 8890
IS_DEV = False

window = None
sServer = None


# GUI API
def js(func: str, *args):
    window.evaluate_js("window.%s(%s)" % (func, ", ".join(json.dumps(a, ensure_ascii=False) for a in args)))


def setHeader(title: str):
    js("setHeader", title)


def log(type: str, msg: str):
    js("log", type, msg)


def setStats(stats: dict):
    js("setStats", stats)


def pushEntry(table: str, text: str):
    js("pushEntry", table, text)


def pushActivity(kind: str, device: int, text: str):
    js("pushActivity", {"kind": kind, "device": device, "text": text})


def setDevices(ports: list):
    js("setDevices", sorted(ports))


def short(b: bytes, n: int = 8) -> str:
    return b[:n].hex() + "…"


class Cloud(Server):
    """在 core 的 Server 外面包一層，把雲端「看得到的東西」顯示在畫面上。
    雲端只看得到密文：位置、加密內容、xtag、同步日誌的密文，看不出關鍵字和文件編號。"""

    def stats(self):
        return {"T": len(self.T), "X": len(self.X), "D": self.diff_count(), "base": self.base}

    def store(self, msg):
        pos, cst, e, alpha, xtag = msg
        super().store(msg)
        pushEntry("T", short(pos) + "  " + short(e, 6))
        if xtag is not None:
            pushEntry("X", short(xtag, 12))

    def append_diffs(self, expected, blobs):
        ok = super().append_diffs(expected, blobs)
        if ok:
            for k, blob in enumerate(blobs):
                pushEntry("D", "#%d  %s  %d B" % (expected + k, short(blob), len(blob)))
        return ok


def handle(cloud: Cloud, s: socket.socket, port: int, pending: dict):
    req = recv_msg(s)
    method, args = req.get("m"), req.get("a", [])

    if method not in ("store", "search", "diff_count", "append_diffs",
                      "fetch_diffs", "get_snapshot", "put_snapshot"):
        send_msg(s, {"err": "unknown method"})
        return

    try:
        result = getattr(cloud, method)(*args)
        send_msg(s, {"r": result})
    except Exception as e:  # 單一請求出錯不要讓整個雲端掛掉
        log("warn", "%s 失敗：%s" % (method, e))
        send_msg(s, {"err": str(e)})
        return

    # 把裝置的請求整理成一行一行的紀錄（雲端只知道數量，不知道內容）
    if method == "store":
        pending[s] = pending.get(s, 0) + 1
    elif method == "append_diffs":
        n = pending.pop(s, 0)
        if result:
            pushActivity("update", port, "收到 %d 筆索引項目、%d 筆同步紀錄" % (n, len(args[1])))
        else:
            pushActivity("warn", port, "同步紀錄位置衝突，請裝置重試")
    elif method == "search":
        val, log_val = result
        n_log = sum(len(x) for x in log_val)
        pushActivity("search", port, "走訪 %d 筆索引項目，回傳 %d 筆日誌紀錄" % (len(val), n_log))
    elif method == "fetch_diffs" and result:
        pushActivity("sync", port, "下載 %d 筆同步紀錄" % len(result))
    elif method == "put_snapshot" and result:
        pushActivity("sync", port, "上傳快照，涵蓋前 %d 筆同步紀錄" % args[0])

    if method in ("store", "append_diffs", "put_snapshot"):
        setStats(cloud.stats())


def start_app():
    global sServer

    setHeader("Cloud Server :" + str(SERVER_PORT))

    cloud = Cloud()
    setStats(cloud.stats())
    setDevices([])

    # list of sockets
    inputs = []
    devices = {}  # socket -> 裝置的 port
    pending = {}  # socket -> 還沒寫同步紀錄的索引項目數

    # Create socket for devices
    sServer = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sServer.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sServer.bind(("", SERVER_PORT))
    sServer.listen(5)

    inputs.append(sServer)

    while True:
        # wait for accept or receive events
        readable, writable, exceptional = select.select(inputs, [], inputs)

        for s in readable:
            if s == sServer:  # new device
                connection, (rip, rport) = s.accept()
                inputs.append(connection)
                devices[connection] = rport
                setDevices(list(devices.values()))
                pushActivity("connect", rport, "已連線")
            else:  # request from device
                try:
                    handle(cloud, s, devices[s], pending)
                except (ConnectionError, OSError):
                    port = devices.pop(s)
                    pending.pop(s, None)
                    inputs.remove(s)
                    s.close()
                    setDevices(list(devices.values()))
                    pushActivity("disconnect", port, "已離線")

        for s in exceptional:
            inputs.remove(s)
            devices.pop(s, None)
            pending.pop(s, None)
            s.close()
            setDevices(list(devices.values()))


def close_app():
    if sServer:
        sServer.close()


def parse_args():
    """視窗位置與大小（可選，錄影用）；不給就維持預設"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--x", type=int)
    parser.add_argument("--y", type=int)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=640)
    return parser.parse_args()


def main():
    global window

    args = parse_args()

    # create a window
    if IS_DEV:
        url = "http://localhost:5173/"
    else:
        url = "gui/server/dist/index.html"

    window = webview.create_window("Cloud Server", url, x=args.x, y=args.y,
                                   width=args.width, height=args.height, min_size=(640, 480))
    webview.start(func=start_app, debug=IS_DEV)
    close_app()


if __name__ == "__main__":
    main()
