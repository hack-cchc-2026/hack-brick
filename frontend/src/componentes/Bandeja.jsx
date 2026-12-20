import { useEffect, useRef, useState } from "react";
import { contar, fechaHora } from "../formato.js";

const DURACION = 10_000;

/** Bandeja de mensajes y avisos de 10 segundos. */
export default function Bandeja({ avisos, alAbrir, conAvisos }) {
  const [abierta, setAbierta] = useState(false);
  const [visibles, setVisibles] = useState([]);
  const ultimo = useRef(null);
  const temporizadores = useRef(new Set());
  const caja = useRef(null);
  const sinLeer = avisos?.filter((a) => !a.leida).length ?? 0;

  useEffect(() => {
    if (!avisos || !conAvisos) return;
    const esNuevo = (a) => (ultimo.current === null ? !a.leida && a.antiguedad * 1000 < DURACION : a.id > ultimo.current);
    const nuevos = avisos.filter(esNuevo);
    ultimo.current = Math.max(ultimo.current ?? 0, avisos[0]?.id ?? 0);
    if (!nuevos.length) return;
    setVisibles((v) => [...nuevos, ...v]);
    for (const { id } of nuevos) {
      const t = setTimeout(() => {
        temporizadores.current.delete(t);
        setVisibles((v) => v.filter((a) => a.id !== id));
      }, DURACION);
      temporizadores.current.add(t);
    }
  }, [avisos, conAvisos]);

  useEffect(() => {
    const pendientes = temporizadores.current;
    return () => pendientes.forEach(clearTimeout);
  }, []);

  useEffect(() => {
    if (!abierta) return;
    const cerrar = (e) => {
      if (e.key === "Escape" || (e.type === "pointerdown" && !caja.current.contains(e.target))) setAbierta(false);
    };
    document.addEventListener("keydown", cerrar);
    document.addEventListener("pointerdown", cerrar);
    return () => {
      document.removeEventListener("keydown", cerrar);
      document.removeEventListener("pointerdown", cerrar);
    };
  }, [abierta]);

  const elegir = (aviso) => {
    setAbierta(false);
    setVisibles((v) => v.filter((a) => a.id !== aviso.id));
    alAbrir(aviso);
  };

  return (
    <div className="bandeja" ref={caja}>
      <button className="boton-bandeja" aria-expanded={abierta} onClick={() => setAbierta(!abierta)}>
        Mensajes
        {sinLeer > 0 && <span className="cuenta" aria-label={contar(sinLeer, "sin leer", "sin leer")}>{sinLeer}</span>}
      </button>
      {abierta && (
        <div className="bandeja-lista">
          {avisos?.length ? (
            avisos.map((a) => (
              <button key={a.id} className={`mensaje ${a.leida ? "" : "mensaje-nuevo"}`} onClick={() => elegir(a)}>
                <strong>{a.titulo}</strong>
                <span>{a.mensaje}</span>
                <time>{fechaHora(a.creada_en)}</time>
              </button>
            ))
          ) : (
            <p className="vacio">Aún no hay mensajes.</p>
          )}
        </div>
      )}
      <div className="avisos" role="status">
        {visibles.map((a) => (
          <button key={a.id} className={`aviso aviso-${a.tipo}`} onClick={() => elegir(a)}>
            <strong>{a.titulo}</strong>
            <span>{a.mensaje}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
