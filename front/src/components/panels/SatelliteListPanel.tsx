import { MAX_SATELLITES_TO_SHOW } from "../../app/constants";
import type { SatelliteInfo } from "../../app/types";
import { Section } from "../common/Section";

type SatelliteListPanelProps = {
  satellites: SatelliteInfo[];
};

// 衛星システム → ISO 3166-1 alpha-2 国コード（flagcdn.com 用）
const SYSTEM_COUNTRY_CODE: Record<string, string> = {
  GPS:     "us",  // アメリカ
  GLONASS: "ru",  // ロシア
  Galileo: "eu",  // ヨーロッパ（flagcdn.com 対応）
  BeiDou:  "cn",  // 中国
  QZSS:    "jp",  // 日本
  SBAS:    "un",  // 国際（国連旗）
};

function FlagIcon({ system }: { system: string }): JSX.Element {
  const code = SYSTEM_COUNTRY_CODE[system];
  if (!code) return <span className="sat-flag-placeholder" />;
  return (
    <img
      className="sat-flag"
      src={`https://flagcdn.com/24x18/${code}.png`}
      srcSet={`https://flagcdn.com/48x36/${code}.png 2x`}
      width={24}
      height={18}
      alt={system}
      title={system}
    />
  );
}

export function SatelliteListPanel({ satellites }: SatelliteListPanelProps): JSX.Element {
  const limited = satellites.slice(0, MAX_SATELLITES_TO_SHOW);

  return (
    <Section title="RECEIVING SATELLITES">
      {limited.length === 0 ? (
        <div className="empty-text">NO SATELLITE DATA</div>
      ) : (
        <ul className="sat-list">
          {limited.map((sat) => (
            <li key={`${sat.system}-${sat.prn}`} className="sat-row">
              <div className="sat-main">
                <FlagIcon system={sat.system} />
                <span className="sat-name">{sat.satellite_name}</span>
              </div>
              <div className="sat-snr">SNR {sat.snr ?? "N/A"}</div>
            </li>
          ))}
        </ul>
      )}
    </Section>
  );
}
