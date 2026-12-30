import { useEffect, useRef, useState } from "react";
import classNames from "classnames";
import "./History.css";

const LABEL: Record<OpType, string> = { add: "新增", delete: "刪除", search: "搜尋" };

const EXAMPLES: { op: OpType; keywords: string; doc: string }[] = [
  { op: "add", keywords: "客廳 溫度", doc: "3" },
  { op: "search", keywords: "客廳 溫度", doc: "" },
  { op: "delete", keywords: "溫度", doc: "3" },
];

function History() {
  const [items, setItems] = useState<IHistoryItem[]>([]);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    window.pushHistory = (item: IHistoryItem) => {
      setItems((prev) => [...prev, item]);
    };
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [items]);

  return (
    <div className="history">
      {items.length === 0 ? (
        <div className="empty">
          <h2>CKSE-DL</h2>
          <p>支援刪除與多裝置同步的多關鍵字可搜尋加密</p>
          <div className="examples">
            {EXAMPLES.map((ex) => (
              <button
                key={ex.op}
                className={classNames(["example", ex.op])}
                onClick={() => window.fillInput?.(ex.op, ex.keywords, ex.doc)}
              >
                <span className="op">{LABEL[ex.op]}</span>
                <span>{ex.keywords}</span>
                {ex.doc ? <span className="doc">→ 文件 {ex.doc}</span> : <></>}
              </button>
            ))}
          </div>
        </div>
      ) : (
        items.map((item, i) => (
          <div key={i} className={classNames(["item", item.op])}>
            <div className="request">
              <span className="op">{LABEL[item.op]}</span>
              {item.keywords.map((w) => (
                <span key={w} className="keyword">
                  {w}
                </span>
              ))}
              {item.doc !== undefined ? <span className="target">文件 {item.doc}</span> : <></>}
            </div>

            <div className="reply">
              {item.op === "search" ? (
                item.result && item.result.length > 0 ? (
                  <div className="docs">
                    {item.result.map((d) => (
                      <span key={d} className="doc">
                        <span className="icon"></span>文件 {d}
                      </span>
                    ))}
                  </div>
                ) : (
                  <span className="none">沒有同時符合的文件</span>
                )
              ) : (
                <span className="done">
                  已上傳 {item.entries} 筆索引項目，並寫入同步日誌
                </span>
              )}
              <span className="ms">{item.ms} ms</span>
            </div>
          </div>
        ))
      )}
      <div ref={endRef}></div>
    </div>
  );
}

export default History;
