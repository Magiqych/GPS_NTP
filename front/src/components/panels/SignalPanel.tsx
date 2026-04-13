import { MAX_SATELLITES_TO_SHOW } from "../../app/constants";
import type { SatelliteInfo } from "../../app/types";
import { SignalBar } from "../common/SignalBar";
import { Section } from "../common/Section";

type SignalPanelProps = {
  satellites: SatelliteInfo[];
};

export function SignalPanel({ satellites }: SignalPanelProps): JSX.Element {
  const list = satellites.slice(0, MAX_SATELLITES_TO_SHOW);

  return (
    <Section title="SIGNAL LEVEL">
      {list.length === 0 ? (
        <div className="empty-text">NO SIGNAL</div>
      ) : (
        <ul className="signal-list">
          {list.map((sat) => (
            <li key={`${sat.system}-${sat.prn}`} className="signal-item">
              <div className="signal-item-title">{sat.satellite_name}</div>
              <SignalBar snr={sat.snr} />
            </li>
          ))}
        </ul>
      )}
    </Section>
  );
}
