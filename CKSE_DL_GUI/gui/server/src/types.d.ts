type LogType = "info" | "warn";
type TableName = "T" | "X" | "D";
type ActivityKind = "update" | "search" | "sync" | "connect" | "disconnect" | "warn";

interface IStats {
  T: number;
  X: number;
  D: number;
  base: number;
}

interface IActivity {
  kind: ActivityKind;
  device: number;
  text: string;
}

interface Window {
  setHeader: (title: string) => void;
  log: (type: LogType, msg: string) => void;
  setStats: (stats: IStats) => void;
  pushEntry: (table: TableName, text: string) => void;
  pushActivity: (item: IActivity) => void;
  setDevices: (ports: number[]) => void;
}
