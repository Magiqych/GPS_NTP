import type { FixState } from "../../app/types";
import { ClockFace } from "./ClockFace";
import { ClockHands } from "./ClockHands";
import { ClockStatus } from "./ClockStatus";

type AnalogClockProps = {
  date: Date;
  fixState: FixState;
};

export function AnalogClock({ date, fixState }: AnalogClockProps): JSX.Element {
  const dateLabel = date.toLocaleDateString("ja-JP", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    weekday: "short"
  });

  return (
    <section className="clock-shell">
      <div className="clock-title">GPS MASTER CLOCK</div>
      <svg className="analog-clock" viewBox="0 0 400 400" role="img" aria-label="GPS analog clock">
        <ClockFace />
        <ClockHands date={date} />
      </svg>
      <ClockStatus fixState={fixState} />
      <div className="clock-date">{dateLabel}</div>
    </section>
  );
}
