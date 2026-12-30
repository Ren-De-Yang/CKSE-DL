import { useEffect, useState } from "react";
import "./LocalState.css";

function LocalState() {
  const [state, setState] = useState<ILocalState>({ W: [], L: [], seen: 0 });
  const [open, setOpen] = useState<boolean>(false);

  useEffect(() => {
    window.setState = (value: ILocalState) => {
      setState(value);
    };
  }, []);

  return (
    <div className="localstate">
      <button className="summary" onClick={() => setOpen(!open)}>
        <span className="item">
          <span className="dot"></span>已同步 {state.seen} 筆
        </span>
        <span className="item">狀態表 {state.W.length}</span>
        <span className="item">刪除紀錄 {state.L.length}</span>
        <span className={open ? "arrow open" : "arrow"}>⌄</span>
      </button>

      {open ? (
        <div className="detail">
          <div className="table">
            <h4>狀態表 W</h4>
            <p className="note">關鍵字 → 更新次數 c</p>
            {state.W.length === 0 ? <p className="empty">空</p> : <></>}
            {state.W.map(([w, c]) => (
              <div key={w} className="row">
                <span>{w}</span>
                <span className="value">{c}</span>
              </div>
            ))}
          </div>
          <div className="table">
            <h4>刪除紀錄集合 L</h4>
            <p className="note">刪除過的 (關鍵字, 文件)</p>
            {state.L.length === 0 ? <p className="empty">空</p> : <></>}
            {state.L.map(([w, d]) => (
              <div key={w + d} className="row">
                <span>{w}</span>
                <span className="value">文件 {d}</span>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <></>
      )}
    </div>
  );
}

export default LocalState;
