type LogType = "info" | "warn";
type OpType = "add" | "delete" | "search";

interface IHistoryItem {
  op: OpType;
  keywords: string[];
  doc?: number;
  entries?: number;
  result?: number[];
  ms: number;
}

interface ILocalState {
  W: [string, number][];
  L: [string, number][];
  seen: number;
}

interface Window {
  setHeader: (title: string) => void;
  log: (type: LogType, msg: string) => void;
  setInputDisabled: (value: boolean) => void;
  setInputVisible: (value: boolean) => void;
  showAnimation: () => void;
  hideAnimation: () => void;
  pushHistory: (item: IHistoryItem) => void;
  setState: (state: ILocalState) => void;
  fillInput: (op: OpType, keywords: string, doc: string) => void;
}

declare const pywebview: {
  api: {
    send?: (op: OpType, keywords: string, doc: string) => void;
  };
};
