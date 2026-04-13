import type { PropsWithChildren, ReactNode } from "react";

type SectionProps = PropsWithChildren<{
  title: string;
  rightSlot?: ReactNode;
}>;

export function Section({ title, rightSlot, children }: SectionProps): JSX.Element {
  return (
    <section className="panel-section">
      <header className="panel-section-header">
        <h2>{title}</h2>
        {rightSlot ? <div className="panel-section-right">{rightSlot}</div> : null}
      </header>
      <div className="panel-section-body">{children}</div>
    </section>
  );
}
