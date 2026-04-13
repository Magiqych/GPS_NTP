import { SNR_MAX } from "../../app/constants";

type SignalBarProps = {
  snr: number | null;
};

function normalizeSnr(snr: number | null): number {
  if (snr === null || Number.isNaN(snr)) {
    return 0;
  }
  return Math.max(0, Math.min(SNR_MAX, snr));
}

export function SignalBar({ snr }: SignalBarProps): JSX.Element {
  const level = normalizeSnr(snr);
  const width = Math.round((level / SNR_MAX) * 100);
  const na = snr === null;

  return (
    <div className="signal-row">
      <div className="signal-track">
        <div className="signal-fill" style={{ width: `${width}%` }} />
      </div>
      <div className="signal-value">{na ? "N/A" : `${snr}`}</div>
    </div>
  );
}
