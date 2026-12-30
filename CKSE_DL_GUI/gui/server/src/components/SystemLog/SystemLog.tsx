import { useEffect, useRef, useState } from "react";
import classNames from "classnames";
import "./SystemLog.css";

interface ISystemLog {
  message: string;
  type: "info" | "warn";
}

function SystemLog() {
  const [logValue, setLogValue] = useState<ISystemLog | undefined>();
  const timer = useRef<number>();

  useEffect(() => {
    window.log = (type: LogType, message: string) => {
      setLogValue({ type, message });

      // 新訊息進來時重新計時，避免舊的計時器把新訊息提早關掉
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => {
        setLogValue(undefined);
      }, 2000);
    };
  }, []);

  return (
    <>
      {logValue ? (
        <div className={classNames(["system-log", logValue.type])}>
          <span>{logValue.message}</span>
        </div>
      ) : (
        <></>
      )}
    </>
  );
}

export default SystemLog;
