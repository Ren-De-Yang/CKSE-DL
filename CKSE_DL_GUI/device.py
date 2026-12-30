import argparse
import json
import os
import sys
import time

import webview

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "core"))

from client import Client  # noqa: E402
from dellog import LOG  # noqa: E402
from net import RemoteServer  # noqa: E402
from sync import KW_MAX, SyncClient  # noqa: E402

SERVER_IP = "127.0.0.1"
SERVER_PORT = 8890
KEY_FILE = os.path.join(BASE_DIR, "keys.bin")  # 同一個使用者的裝置共用這組金鑰
IS_DEV = False

window = None
cloud = None
device = None


# GUI API
def js(func: str, *args):
    window.evaluate_js("window.%s(%s)" % (func, ", ".join(json.dumps(a, ensure_ascii=False) for a in args)))


def setHeader(title: str):
    js("setHeader", title)


def log(type: str, msg: str):
    js("log", type, msg)


def showAnimation():
    js("showAnimation")


def hideAnimation():
    js("hideAnimation")


def setInputDisabled(value: bool):
    js("setInputDisabled", value)


def setInputVisible(value: bool):
    js("setInputVisible", value)


def pushHistory(item: dict):
    js("pushHistory", item)


def setState():
    """把本地狀態（狀態表 W、刪除紀錄集合 L）顯示在畫面上"""
    W = [[w.replace(LOG, "‖log"), c] for w, (s, c) in sorted(device.client.w.items())]
    L = [[w, d] for w, d in sorted(device.logged)]
    js("setState", {"W": W, "L": L, "seen": device.seen})


def load_keys():
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f:
            data = f.read()
        return tuple(data[i:i + 32] for i in range(0, 128, 32))

    client = Client()
    with open(KEY_FILE, "wb") as f:
        f.write(b"".join(client.keys))
    return client.keys


def parse_keywords(text: str) -> list[str]:
    keywords = list(dict.fromkeys(text.split()))  # 去掉重複、保留順序
    for w in keywords:
        if len((w + LOG).encode()) > KW_MAX:
            raise ValueError("關鍵字「%s」太長" % w)
    return keywords


class API:
    def __init__(self):
        global cloud, device

        # Connect to cloud server
        cloud = RemoteServer(SERVER_IP, SERVER_PORT)
        device = SyncClient(Client(load_keys()), cloud)

    def send(self, op: str, keywords: str, doc: str):
        setInputDisabled(True)
        showAnimation()

        try:
            words = parse_keywords(keywords)
            if not words:
                raise ValueError("請輸入關鍵字")

            start = time.perf_counter()

            if op == "search":
                result = sorted(device.search(words))
                item = {"op": op, "keywords": words, "result": result}
                msg = "搜尋到 %d 份文件" % len(result)
            else:
                if not doc.strip().isdigit() or int(doc) <= 0:
                    raise ValueError("文件編號要是大於 0 的整數")
                document_id = int(doc)

                n = 0
                for w in words:
                    n += device.add(w, document_id) if op == "add" else device.delete(w, document_id)

                item = {"op": op, "keywords": words, "doc": document_id, "entries": n}
                msg = "%s完成，上傳 %d 筆索引項目" % ("新增" if op == "add" else "刪除", n)

            item["ms"] = round((time.perf_counter() - start) * 1000, 1)
            pushHistory(item)
            setState()
            log("info", msg)
        except ValueError as e:
            log("warn", str(e))
        except Exception as e:
            log("warn", "失敗：%s" % e)

        hideAnimation()
        setInputDisabled(False)


def start_app():
    setHeader("Device " + str(cloud.sock.getsockname()[1]))

    # 開機先把其他裝置做過的更新同步下來
    device.pull()
    setState()
    log("info", "已同步 %d 筆同步紀錄" % device.seen)

    setInputVisible(True)


def close_app():
    cloud.close()


def parse_args():
    """視窗位置與大小（可選）；不給就維持預設"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--x", type=int)
    parser.add_argument("--y", type=int)
    parser.add_argument("--width", type=int, default=460)
    parser.add_argument("--height", type=int, default=700)
    return parser.parse_args()


def main():
    global window

    args = parse_args()

    # create a window
    if IS_DEV:
        url = "http://localhost:5173/"
    else:
        url = "gui/device/dist/index.html"

    api = API()

    window = webview.create_window("Device", url, js_api=api, x=args.x, y=args.y,
                                   width=args.width, height=args.height, min_size=(380, 480))
    webview.start(func=start_app, debug=IS_DEV)
    close_app()


if __name__ == "__main__":
    main()
