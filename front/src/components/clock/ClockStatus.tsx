import type { FixState } from "../../app/types";
import { StatusBadge } from "../common/StatusBadge";

type ClockStatusProps = {
  fixState: FixState;
};

function toneByFixState(fixState: FixState): "ok" | "warn" | "error" {
  if (fixState === "LOCKED") {
    return "ok";
  }
  if (fixState === "HOLDOVER") {
    return "warn";
  }
  return "error";
}

export function ClockStatus({ fixState }: ClockStatusProps): JSX.Element {
  return (
    <div className="clock-status-row">
      <span className="clock-status-label">CLOCK STATUS</span>
      <StatusBadge label={fixState} tone={toneByFixState(fixState)} />
    </div>
  );
}
