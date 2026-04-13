type ClockHandsProps = {
  date: Date;
};

export function ClockHands({ date }: ClockHandsProps): JSX.Element {
  const ms = date.getMilliseconds();
  const sec = date.getSeconds() + ms / 1000;
  const min = date.getMinutes() + sec / 60;
  const hour = (date.getHours() % 12) + min / 60;

  const secDeg = sec * 6;
  const minDeg = min * 6;
  const hourDeg = hour * 30;

  return (
    <g className="clock-hands">
      <line
        x1="200"
        y1="212"
        x2="200"
        y2="120"
        className="hand-hour"
        transform={`rotate(${hourDeg} 200 200)`}
      />
      <line
        x1="200"
        y1="220"
        x2="200"
        y2="90"
        className="hand-minute"
        transform={`rotate(${minDeg} 200 200)`}
      />
      <line
        x1="200"
        y1="226"
        x2="200"
        y2="66"
        className="hand-second"
        transform={`rotate(${secDeg} 200 200)`}
      />
      <circle cx="200" cy="200" r="11" className="clock-center-cap" />
      <circle cx="200" cy="200" r="5" className="clock-center-core" />
    </g>
  );
}
