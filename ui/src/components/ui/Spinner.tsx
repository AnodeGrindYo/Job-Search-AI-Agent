export function Spinner({ small = false }: { small?: boolean }) {
  return (
    <span
      className={small ? "spinner spinner--sm" : "spinner"}
      role="progressbar"
      aria-label="Chargement"
    />
  );
}
