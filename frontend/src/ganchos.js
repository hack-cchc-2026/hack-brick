import { useCallback, useEffect, useRef, useState } from "react";

/** Carga datos, los refresca cada `cada` ms y descarta respuestas de una consulta anterior. */
export function useDatos(cargar, dependencias, cada = 0) {
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState("");
  const turno = useRef(0);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const recargar = useCallback(async () => {
    const mio = ++turno.current;
    try {
      const nuevos = await cargar();
      if (mio === turno.current) {
        setDatos(nuevos);
        setError("");
      }
    } catch (fallo) {
      if (mio === turno.current) setError(fallo.message);
    }
  }, dependencias);

  useEffect(() => {
    let temporizador;
    let activo = true;
    const ciclo = async () => {
      await recargar();
      if (activo && cada) temporizador = setTimeout(ciclo, cada);
    };
    ciclo();
    return () => {
      activo = false;
      turno.current++;
      clearTimeout(temporizador);
    };
  }, [recargar, cada]);

  return { datos, error, recargar, setDatos };
}

/** Ejecuta una acción a la vez y expone su error. */
export function useAccion() {
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState("");
  const ejecutar = async (accion) => {
    if (ocupado) return;
    setOcupado(true);
    setError("");
    try {
      await accion();
    } catch (fallo) {
      setError(fallo.message);
    } finally {
      setOcupado(false);
    }
  };
  return { ocupado, error, ejecutar };
}
