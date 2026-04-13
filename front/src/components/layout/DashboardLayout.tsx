import type { PropsWithChildren, ReactNode } from "react";

type DashboardLayoutProps = PropsWithChildren<{
  left: ReactNode;
  right: ReactNode;
}>;

export function DashboardLayout({ left, right }: DashboardLayoutProps): JSX.Element {
  return (
    <div className="dashboard-root">
      <main className="dashboard-main">
        <div className="dashboard-left">{left}</div>
        <aside className="dashboard-right">{right}</aside>
      </main>
    </div>
  );
}
