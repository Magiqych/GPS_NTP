function TickMarks(): JSX.Element {
  const marks = Array.from({ length: 60 }, (_, i) => i);
  return (
    <g>
      {marks.map((idx) => {
        const angle = (idx * 6 * Math.PI) / 180;
        const major = idx % 5 === 0;
        const r1 = major ? 160 : 167;
        const r2 = 176;
        const x1 = 200 + r1 * Math.sin(angle);
        const y1 = 200 - r1 * Math.cos(angle);
        const x2 = 200 + r2 * Math.sin(angle);
        const y2 = 200 - r2 * Math.cos(angle);
        return (
          <line
            key={idx}
            x1={x1}
            y1={y1}
            x2={x2}
            y2={y2}
            className={major ? "tick-major" : "tick-minor"}
          />
        );
      })}
    </g>
  );
}

function CardinalNumbers(): JSX.Element {
  const labels = [
    { text: "12", x: 200, y: 78 },
    { text: "3", x: 322, y: 206 },
    { text: "6", x: 200, y: 334 },
    { text: "9", x: 78, y: 206 }
  ];

  return (
    <g>
      {labels.map((item) => (
        <text key={item.text} x={item.x} y={item.y} textAnchor="middle" className="clock-number">
          {item.text}
        </text>
      ))}
    </g>
  );
}

export function ClockFace(): JSX.Element {
  return (
    <>
      <circle cx="200" cy="200" r="184" className="clock-ring-outer" />
      <circle cx="200" cy="200" r="176" className="clock-ring-inner" />
      <circle cx="200" cy="200" r="170" className="clock-face" />
      <TickMarks />
      <CardinalNumbers />
    </>
  );
}
