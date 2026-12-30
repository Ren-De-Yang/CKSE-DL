import { FormEvent, useEffect, useRef, useState } from "react";
import classNames from "classnames";
import "./InputBox.css";

const OPS: { op: OpType; label: string; hint: string }[] = [
  { op: "add", label: "新增", hint: "要加到文件的關鍵字，用空白分開" },
  { op: "delete", label: "刪除", hint: "要從文件移除的關鍵字，用空白分開" },
  { op: "search", label: "搜尋", hint: "要同時包含的關鍵字，用空白分開" },
];

function InputBox() {
  const keywordRef = useRef<HTMLInputElement>(null);
  const docRef = useRef<HTMLInputElement>(null);
  const [op, setOp] = useState<OpType>("add");
  const [disabled, setDisabled] = useState<boolean>(false);
  const [apiExists, setApiExists] = useState(false);

  useEffect(() => {
    window.setInputVisible = (value: boolean) => {
      setApiExists(value);
    };

    window.setInputDisabled = (value: boolean) => {
      setDisabled(value);
    };

    window.fillInput = (value: OpType, keywords: string, doc: string) => {
      setOp(value);
      // 等切換完、文件編號欄位出現後再填
      setTimeout(() => {
        if (keywordRef.current) keywordRef.current.value = keywords;
        if (docRef.current) docRef.current.value = doc;
        keywordRef.current?.focus();
      });
    };
  }, []);

  const submit = (ev: FormEvent<HTMLFormElement>) => {
    ev.preventDefault();

    if (keywordRef.current && !disabled && pywebview.api.send) {
      const doc = op === "search" ? "" : docRef.current?.value ?? "";
      pywebview.api.send(op, keywordRef.current.value, doc);
    }
  };

  return apiExists ? (
    <form className={classNames(["inputbox", op])} onSubmit={submit}>
      <div className="ops">
        {OPS.map(({ op: value, label }) => (
          <button
            key={value}
            type="button"
            className={classNames(["op", value, { active: op === value }])}
            onClick={() => setOp(value)}
            disabled={disabled}
          >
            {label}
          </button>
        ))}
      </div>

      <fieldset>
        <input
          ref={keywordRef}
          className="keywords"
          type="text"
          placeholder={OPS.find((o) => o.op === op)?.hint}
          disabled={disabled}
          required
        />
        {op !== "search" ? (
          <input
            ref={docRef}
            className="doc"
            type="number"
            min={1}
            placeholder="文件編號"
            disabled={disabled}
            required
          />
        ) : (
          <></>
        )}
        <button className="send" disabled={disabled}>
          {disabled ? (
            <span className="spinner"></span>
          ) : (
            <svg height="21" viewBox="0 0 21 21" width="21" xmlns="http://www.w3.org/2000/svg">
              <g
                fill="none"
                fillRule="evenodd"
                stroke="currentColor"
                strokeLinecap="round"
                strokeLinejoin="round"
                transform="translate(3 2)"
              >
                <path d="m15.5.465-8 8.033" />
                <path d="m10.5 16.5-3-8.002-7-2.998 15-5z" />
              </g>
            </svg>
          )}
        </button>
      </fieldset>
    </form>
  ) : (
    <></>
  );
}

export default InputBox;
