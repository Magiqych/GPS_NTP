import type { ConnectionState, GpsCurrent } from "../../app/types";
import { Section } from "../common/Section";
import { StatusBadge } from "../common/StatusBadge";

type StatusPanelProps = {
  current: GpsCurrent;
  connectionState: ConnectionState;
};

function formatIso(value: string | null): string {
  if (!value) {
    return "--";
  }
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) {
    return "--";
  }
  return d.toLocaleString("ja-JP", { hour12: false });
}

function toneByConnection(state: ConnectionState): "ok" | "warn" | "error" {
  if (state === "CONNECTED") {
    return "ok";
  }
  if (state === "DEGRADED") {
    return "warn";
  }
  return "error";
}

export function StatusPanel({ current, connectionState }: StatusPanelProps): JSX.Element {
  return (
    <Section
      title="SYSTEM STATUS"
      rightSlot={<StatusBadge label={connectionState} tone={toneByConnection(connectionState)} />}
    >
      <dl className="kv-grid">
        <dt>GPS LINK</dt>
        <dd>{current.gps_connected ? "CONNECTED" : "DISCONNECTED"}</dd>

        <dt>FIX</dt>
        <dd>{current.fix_status || "Unknown"}</dd>

        <dt>UTC</dt>
        <dd>{formatIso(current.utc_datetime)}</dd>

        <dt>LOCAL</dt>
        <dd>{formatIso(current.local_datetime)}</dd>

        <dt>SAT IN USE</dt>
        <dd>{current.satellites_in_use ?? "--"}</dd>

        <dt>SAT IN VIEW</dt>
        <dd>{current.satellites_in_view ?? "--"}</dd>
      </dl>
    </Section>
  );
}
