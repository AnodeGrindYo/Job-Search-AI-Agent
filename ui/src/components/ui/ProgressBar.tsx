interface ProgressBarProps {
  /** Ratio between 0 and 1. */
  ratio: number;
}

export function ProgressBar({ ratio }: ProgressBarProps) {
  const clamped = Math.max(0, Math.min(1, ratio));
  return (
    <div
      className="progress"
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(clamped * 100)}
    >
      <div className="progress__fill" style={{ width: `${clamped * 100}%` }} />
    </div>
  );
}
