import { useEffect, useState } from "react";
import classNames from "classnames";
import "./Activity.css";

const MAX_ITEMS = 200;

const LABEL: Record<ActivityKind, string> = {
  update: "更新",
  search: "搜尋",
  sync: "同步",
  connect: "連線",
  disconnect: "離線",
  warn: "警告",
};

interface IItem extends IActivity {
  id: number;
  time: string;
}

let nextId = 0;

function Activity() {
  const [items, setItems] = useState<IItem[]>([]);

  useEffect(() => {
    window.pushActivity = (item: IActivity) => {
      const time = new Date().toLocaleTimeString("zh-TW", { hour12: false });
      setItems((prev) => [{ ...item, id: nextId++, time }, ...prev].slice(0, MAX_ITEMS));
    };
  }, []);

  return (
    <section className="activity">
      <h3>請求紀錄</h3>
      <p className="note">雲端只知道收到幾筆，看不到內容</p>

      <div className="items">
        {items.length === 0 ? (
          <p className="empty">尚無請求</p>
        ) : (
          items.map((item) => (
            <div key={item.id} className={classNames(["item", item.kind])}>
              <div className="meta">
                <span className="kind">{LABEL[item.kind]}</span>
                <span className="device">裝置 {item.device}</span>
                <span className="time">{item.time}</span>
              </div>
              <div className="text">{item.text}</div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}

export default Activity;
