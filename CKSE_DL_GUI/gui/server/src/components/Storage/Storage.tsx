import { useEffect, useState } from "react";
import classNames from "classnames";
import "./Storage.css";

const MAX_ROWS = 300;

const TABLES: { name: TableName; title: string; note: string }[] = [
  { name: "T", title: "索引表 T", note: "位置 → 加密的 (cst, e, α)" },
  { name: "X", title: "交叉標籤集合 X", note: "只在第一次新增時產生" },
  { name: "D", title: "同步日誌 D", note: "每次更新固定 3 筆密文" },
];

interface IRow {
  id: number;
  text: string;
}

let nextId = 0;

function Storage() {
  const [stats, setStats] = useState<IStats>({ T: 0, X: 0, D: 0, base: 0 });
  const [rows, setRows] = useState<Record<TableName, IRow[]>>({ T: [], X: [], D: [] });

  useEffect(() => {
    window.setStats = (value: IStats) => {
      setStats(value);
    };

    window.pushEntry = (table: TableName, text: string) => {
      setRows((prev) => ({
        ...prev,
        [table]: [{ id: nextId++, text }, ...prev[table]].slice(0, MAX_ROWS),
      }));
    };
  }, []);

  return (
    <div className="storage">
      {TABLES.map(({ name, title, note }) => (
        <section key={name} className={classNames(["table", name])}>
          <div className="title">
            <h3>{title}</h3>
            <span className="count">{stats[name]}</span>
          </div>
          <p className="note">
            {note}
            {name === "D" && stats.base > 0 ? `，前 ${stats.base} 筆已併入快照` : ""}
          </p>

          <div className="rows">
            {rows[name].length === 0 ? (
              <p className="empty">尚無資料</p>
            ) : (
              rows[name].map((row) => (
                <div key={row.id} className="row">
                  {row.text}
                </div>
              ))
            )}
          </div>
        </section>
      ))}
    </div>
  );
}

export default Storage;
