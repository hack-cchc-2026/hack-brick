export default function Girador({ giro, alGirar, hacia }) {
  return (
    <button className="girador" onClick={alGirar} aria-label={`Cambiar a la vista de ${hacia}`} title={`Cambiar a ${hacia}`}>
      <svg viewBox="0 0 48 48" aria-hidden="true" style={{ transform: `rotate(${giro}deg)` }}>
        <path d="M40 24a16 16 0 1 1-5.2-11.8" />
        <path d="M36 4v9h-9" />
      </svg>
    </button>
  );
}
