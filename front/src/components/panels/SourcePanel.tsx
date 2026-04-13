import type { ClockSourceState } from "../../app/types";
import { Section } from "../common/Section";
import { StatusBadge } from "../common/StatusBadge";

type SourcePanelProps = {
  sourceState: ClockSourceState;
  errorMessage: string | null;
};

function formatTime(value: string | null): string {
  if (!value) {
    return "--";
  }
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) {
    return "--";
  }
  return d.toLocaleTimeString("ja-JP", { hour12: false });
}

export function SourcePanel({ sourceState, errorMessage }: SourcePanelProps): JSX.Element {
  const wsLabel = sourceState.websocketConnected ? "ONLINE" : "OFFLINE";
  const apiLabel = sourceState.apiReachable ? "OK" : "FAIL";
  const syncLabel = sourceState.syncState;

  return (
    <Section title="CLOCK SOURCE">
      <div className="source-grid">
        <div className="source-row">
          <span>GPS SYNC</span>
          <StatusBadge label={syncLabel} tone={syncLabel === "GPS_SYNC" ? "ok" : "warn"} />
        </div>
        <div className="source-row">
          <span>WS LINK</span>
          <StatusBadge label={wsLabel} tone={sourceState.websocketConnected ? "ok" : "warn"} />
        </div>
        <div className="source-row">
          <span>REST API</span>
          <StatusBadge label={apiLabel} tone={sourceState.apiReachable ? "ok" : "error"} />
        </div>
        <div className="source-row">
          <span>LAST UPDATE</span>
          <span className="mono">{formatTime(sourceState.lastUpdateIso)}</span>
        </div>
        <div className="source-row">
          <span>ERROR</span>
          <span className="mono">{errorMessage ?? "NONE"}</span>
        </div>
      </div>
    </Section>
  );
}
