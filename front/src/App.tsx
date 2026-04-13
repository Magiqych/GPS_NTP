import { AnalogClock } from "./components/clock/AnalogClock";
import { DashboardLayout } from "./components/layout/DashboardLayout";
import { SatelliteListPanel } from "./components/panels/SatelliteListPanel";
import { SignalPanel } from "./components/panels/SignalPanel";
import { SourcePanel } from "./components/panels/SourcePanel";
import { StatusPanel } from "./components/panels/StatusPanel";
import { useClock } from "./hooks/useClock";
import { useGpsState } from "./hooks/useGpsState";

export default function App(): JSX.Element {
  const { current, satellites, connectionState, fixState, sourceState, errorMessage } = useGpsState();
  const clockDate = useClock(current.local_datetime);

  return (
    <DashboardLayout
      left={<AnalogClock date={clockDate} fixState={fixState} />}
      right={
        <div className="panel-stack">
          <StatusPanel current={current} connectionState={connectionState} />
          <SatelliteListPanel satellites={satellites} />
          <SignalPanel satellites={satellites} />
          <SourcePanel sourceState={sourceState} errorMessage={errorMessage} />
        </div>
      }
    />
  );
}
