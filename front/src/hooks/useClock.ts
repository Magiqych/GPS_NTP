import { useEffect, useMemo, useRef, useState } from "react";

export function useClock(baseLocalIso: string | null): Date {
  const [nowMs, setNowMs] = useState<number>(Date.now());
  const baseTimeRef = useRef<number | null>(null);
  const basePerfRef = useRef<number | null>(null);

  useEffect(() => {
    if (!baseLocalIso) {
      return;
    }
    const parsed = Date.parse(baseLocalIso);
    if (Number.isNaN(parsed)) {
      return;
    }
    baseTimeRef.current = parsed;
    basePerfRef.current = performance.now();
    setNowMs(parsed);
  }, [baseLocalIso]);

  useEffect(() => {
    let frame = 0;

    const update = () => {
      const baseTime = baseTimeRef.current;
      const basePerf = basePerfRef.current;
      if (baseTime !== null && basePerf !== null) {
        const elapsedMs = performance.now() - basePerf;
        setNowMs(baseTime + elapsedMs);
      } else {
        setNowMs(Date.now());
      }
      frame = window.requestAnimationFrame(update);
    };

    frame = window.requestAnimationFrame(update);
    return () => {
      window.cancelAnimationFrame(frame);
    };
  }, []);

  return useMemo(() => new Date(nowMs), [nowMs]);
}
