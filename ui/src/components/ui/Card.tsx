import type { ReactNode } from "react";

interface CardProps {
  title?: ReactNode;
  /** Extra header content (actions, badges) aligned right. */
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Card({ title, actions, children, className }: CardProps) {
  return (
    <section className={className ? `card ${className}` : "card"}>
      {(title || actions) && (
        <header className="card__header">
          {title && <h2 className="card__title">{title}</h2>}
          {actions && (
            <>
              <span className="spacer" />
              {actions}
            </>
          )}
        </header>
      )}
      <div className="card__body">{children}</div>
    </section>
  );
}
